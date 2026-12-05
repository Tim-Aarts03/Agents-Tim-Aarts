import assert from "node:assert/strict";
import test from "node:test";
import * as e from "../engine.js";
import { visitUrl } from "../counter.js";
import { cleanState, estimateRuns } from "../state.js";
import { mergeRuns, parseActivities, parseDate, readExport } from "../strava.js";

const TODAY = "2026-12-04"; // Friday

const run = (day, km, pace = 360, extra = {}) => ({ day, km, time_s: km * pace, hr: 135, source: "log", ...extra });

/** A fictional runner: `perWeek` runs of `km` for `weeks` weeks, ending `gap` days before TODAY. */
function runner({ km = 8, perWeek = 3, weeks = 8, gap = 2, profile = {} } = {}) {
  const state = e.emptyState("2026-10-01");
  state.profile = { ...state.profile, runDays: [1, 3, 5, 7], maxHr: 190, ...profile };
  for (let w = 0; w < weeks; w++) {
    for (let i = 0; i < perWeek; i++) state.runs.push(run(e.addDays(TODAY, -gap - w * 7 - i * 2), km));
  }
  state.runs.sort((a, b) => a.day.localeCompare(b.day));
  return state;
}

test("dates: weekday, monday and crossing daylight saving time", () => {
  assert.equal(e.weekday(TODAY), 5);
  assert.equal(e.weekday("2026-12-06"), 7);
  assert.equal(e.mondayOf("2026-12-06"), "2026-11-30");
  assert.equal(e.addDays("2026-10-24", 2), "2026-10-26");
});

test("times are parsed strictly", () => {
  assert.equal(e.parseTime("1:02:03"), 3723);
  assert.equal(e.parseTime("21:23"), 1283);
  assert.equal(e.parseTime("30"), null);
  assert.equal(e.parseTime("abc"), null);
});

test("VDOT matches Daniels' table", () => {
  assert.ok(Math.abs(e.vdot(5, 19 * 60 + 57) - 50) < 0.3);
  assert.ok(Math.abs(e.fitnessAfterBreak(14) - 0.973) < 1e-9);
  assert.equal(e.fitnessAfterBreak(200), 0.8);
});

test("heart zones match the Python tool", () => {
  assert.equal(e.heartZones(197)[1].high, 137);
});

test("a session never exceeds 110% of the longest run in 30 days", () => {
  for (const goal of ["fit", "10k", "marathon"]) {
    for (const km of [4, 8, 15]) {
      const state = runner({ km, profile: { goal } });
      for (let i = 0; i < 7; i++) {
        const s = e.planSession(state, e.addDays(TODAY, i), TODAY);
        assert.ok((s.km ?? 0) <= km * 1.1 + 0.001, `${goal} ${km} ${s.title} ${s.km}`);
      }
    }
  }
});

test("at most one hard session per week, and none for someone tired", () => {
  const state = runner({ km: 10, perWeek: 3 });
  const week = Array.from({ length: 7 }, (_, i) => e.planSession(state, e.addDays(TODAY, i), TODAY));
  assert.ok(week.filter((s) => s.type === "quality").length <= 1);
  state.runs.slice(-2).forEach((r) => { r.feel = 2; });
  const tired = Array.from({ length: 7 }, (_, i) => e.planSession(state, e.addDays(TODAY, i), TODAY));
  assert.equal(tired.filter((s) => s.type === "quality").length, 0);
});

test("three weeks off: welcome back at half the distance", () => {
  const s = e.planSession(runner({ km: 10, gap: 21 }), TODAY);
  assert.match(s.why, /Welkom terug. Je liep 21 dagen niet/);
  assert.ok(s.km <= 5);
});

test("35 days off still has a limit (no recent run to compare with)", () => {
  const s = e.planSession(runner({ km: 12, gap: 35 }), TODAY);
  assert.ok(s.km <= 6);
  assert.match(s.blocks[1].what, /wandelen/);
});

test("after the break the rebuild lasts as long as the break", () => {
  const state = runner({ km: 10, gap: 20 + 5 });
  state.runs.push(run(e.addDays(TODAY, -5), 5));
  assert.equal(e.returnPhase(state.runs, TODAY).factor, 0.5);
  assert.equal(e.returnPhase(state.runs, e.addDays(TODAY, 4)).factor, 0.5);
  state.runs.push(run(e.addDays(TODAY, 4), 5));
  assert.equal(e.returnPhase(state.runs, e.addDays(TODAY, 8)).factor, 0.75);
});

test("a very long break starts with walking and running", () => {
  const s = e.planSession(runner({ gap: 100 }), TODAY);
  assert.equal(s.type, "walkrun");
  assert.match(s.why, /Welkom terug/);
});

test("a beginner moves up after two good sessions and back after a hard one", () => {
  const state = e.emptyState(TODAY);
  assert.equal(e.walkRunStep(state, TODAY), 0);
  const add = (offset, step, feel) => state.runs.push(run(e.addDays(TODAY, offset), 2, 500, { step, feel }));
  add(0, 0, 4);
  assert.equal(e.walkRunStep(state, e.addDays(TODAY, 2)), 0);
  add(2, 0, 4);
  assert.equal(e.walkRunStep(state, e.addDays(TODAY, 4)), 1);
  add(4, 1, 2);
  assert.equal(e.walkRunStep(state, e.addDays(TODAY, 6)), 0);
  assert.equal(e.walkRunStep(state, e.addDays(TODAY, 30)), 0);
});

test("a beginner who finishes the programme gets a normal plan", () => {
  const state = e.emptyState(TODAY);
  state.profile.runDays = [1, 3, 5, 7];
  for (const d of [0, 2]) state.runs.push(run(e.addDays(TODAY, d), 4.2, 430, { step: 9, feel: 4 }));
  const s = e.planSession(state, e.addDays(TODAY, 5));
  assert.notEqual(s.type, "walkrun");
  assert.notEqual(s.type, "rest");
  state.runs.forEach((r) => { r.km = 2.8; }); // too short to estimate a pace
  assert.equal(e.planSession(state, e.addDays(TODAY, 5)).type, "walkrun");
});

test("pain means rest until the runner says it is gone", () => {
  const state = runner();
  state.runs.at(-1).pain = true;
  assert.equal(e.planSession(state, TODAY).pain, true);
  state.painClearedOn = TODAY;
  const s = e.planSession(state, TODAY);
  assert.notEqual(s.type, "rest");
  assert.match(s.why, /pijn is weg/);
  state.runs.push(run(TODAY, 5, 360, { feel: 4 }));
  assert.doesNotMatch(e.planSession(state, "2026-12-06", TODAY).why, /pijn/);
});

test("check-ins change today's session", () => {
  const state = runner({ km: 12 });
  const normal = e.planSession(state, TODAY);
  state.checkins[TODAY] = "heavy";
  assert.ok(e.planSession(state, TODAY).km < normal.km);
  state.checkins[TODAY] = "time";
  assert.ok(e.planSession(state, TODAY).minutes[1] <= 31);
  state.checkins[TODAY] = "sick";
  assert.equal(e.planSession(state, TODAY).type, "rest");
});

test("marathon: taper, race day and a warning for a date that is too close", () => {
  const state = runner({ km: 15, profile: { goal: "marathon", goalDate: e.addDays(TODAY, 10) } });
  assert.match(e.planSession(state, TODAY).why, /wedstrijd komt eraan/);
  assert.equal(e.planSession(state, e.addDays(TODAY, 10), TODAY).type, "race");
  assert.match(e.goalAdvice(state, TODAY), /latere datum/);
  state.profile.goalDate = e.addDays(TODAY, 300);
  assert.equal(e.goalAdvice(state, TODAY), null);
});

/** Follows the plan day by day; returns the longest run per week. */
function follow(state, weeks, feel = 3) {
  const longest = [];
  for (let i = 0; i < weeks * 7; i++) {
    const day = e.addDays("2026-12-07", i);
    const s = e.planSession(state, day);
    if (i % 7 === 0) longest.push(0);
    if (!s.km || s.type === "race") continue;
    const recent = Math.max(...state.runs.filter((r) => r.day >= e.addDays(day, -30)).map((r) => r.km));
    assert.ok(s.km <= recent * 1.1 + 0.001, `${day} ${s.km} after ${recent}`);
    longest[longest.length - 1] = Math.max(longest.at(-1), s.km);
    state.runs.push(run(day, s.km, 360, { feel, plannedType: s.type }));
  }
  return longest;
}

test("marathon: the long run grows to 25 km or more, then three shorter weeks", () => {
  const state = runner({ km: 10, perWeek: 4, weeks: 8, profile: { goal: "marathon", goalDate: e.addDays("2026-12-07", 22 * 7 - 1) } });
  const longest = follow(state, 22);
  assert.ok(Math.max(...longest) >= 25, longest.join(" "));
  const [a, b, c, d] = longest.slice(-4);
  assert.ok(a > b && b > c && c > d, longest.join(" "));
});

test("intervals last at least two minutes and twelve in total, also at 20 km a week", () => {
  for (const km of [5, 8, 12]) {
    const state = runner({ km, perWeek: 4, weeks: 6, profile: { goal: "10k", qualityDay: 3 } });
    const s = ["2026-12-09", "2026-12-16"].map((d) => e.planSession(state, d, TODAY)).find((x) => x.title === "Intervallen");
    const hard = s.segments.filter((x) => x.zone === 5).map((x) => x.min);
    assert.ok(Math.min(...hard) >= 2 && hard.reduce((a, b) => a + b, 0) >= 12);
    assert.match(s.blocks[1].hr, /^je kunt alleen losse woorden zeggen/);
  }
});

test("little time on the hard day: short but still hard", () => {
  const state = runner({ km: 10, perWeek: 4, profile: { qualityDay: 3 } });
  state.checkins["2026-12-09"] = "time";
  const s = e.planSession(state, "2026-12-09", TODAY);
  assert.equal(s.type, "quality");
  assert.ok(s.minutes[1] <= 30);
});

test("good runs give a little more, a heavy run nothing extra", () => {
  const km = (feel) => {
    const state = runner({ km: 5, perWeek: 3, weeks: 3, profile: { runDays: [5, 7] } });
    state.runs.forEach((r) => { r.feel = 3; });
    state.runs.slice(-3).forEach((r) => { r.feel = feel; });
    if (feel === 2) state.runs.at(-2).feel = 3;
    return e.planSession(state, TODAY);
  };
  assert.match(km(4).why, /iets meer/);
  assert.match(km(2).why, /niets bij/);
});

test("the plan follows someone's own long and hard day", () => {
  const state = runner({ weeks: 0, profile: { runDays: [1, 3, 5, 7] } });
  for (let i = 42; i > 0; i--) {
    const day = e.addDays(TODAY, -i);
    const habit = { 1: [12, 357], 3: [10, 305], 5: [6.5, 380] }[e.weekday(day)];
    if (habit) state.runs.push(run(day, ...habit));
  }
  const [sunday, monday, wednesday] = ["2026-12-06", "2026-12-07", "2026-12-09"].map((d) => e.planSession(state, d, TODAY));
  assert.equal(sunday.type, "easy");
  assert.equal(monday.type, "long");
  assert.ok(monday.km >= 11 && monday.km <= 13.2, String(monday.km));
  assert.equal(wednesday.type, "quality");
  state.profile.longDay = 7; // an own choice always wins
  assert.equal(e.planSession(state, "2026-12-06", TODAY).type, "long");
});

test("a single GPS error does not set the paces", () => {
  const state = runner();
  const before = e.estimateFitness(state, TODAY).value;
  state.runs.push(run(e.addDays(TODAY, -1), 5, 170));
  assert.ok(Math.abs(e.estimateFitness(state, TODAY).value - before) < 0.5);
});

test("progress gives an honest verdict", () => {
  assert.equal(e.progress(e.emptyState(TODAY), TODAY).status, "new");
  assert.equal(e.progress(runner({ perWeek: 4, gap: 0 }), TODAY).status, "good");
  assert.match(e.progress(runner({ gap: 20 }), TODAY).title, /20 dagen/);
});

// ---------- Strava ----------

const DUTCH = `Activiteits-ID,Datum van activiteit,Naam activiteit,Activiteitstype,Afstand,Max. hartslag,Beweegtijd,Afstand,Max. hartslag,Gemiddelde hartslag
1,"2 dec 2026, 11:26:06","Rondje, ""snel""",Hardloopsessie,"5,01",180,1500,5010.5,181,150
2,"3 mrt 2026, 10:00:00",Baantjes,Zwemmen,"1,00",,1800,1000,,
3,"1 dec 2026, 10:00:00",Rustig,Hardloopsessie,"7,00",170,2700,7000,170,
4,"26 dec 2025, 10:00:00",Per ongeluk,Hardloopsessie,"0,00",,4,3,,
`;

test("Strava export: Dutch and English, only runs, metres", () => {
  const { runs, maxHr } = parseActivities(DUTCH);
  assert.deepEqual(runs.map((r) => r.day), ["2026-12-01", "2026-12-02"]); // oldest first, no accidental start
  assert.deepEqual(runs[1], { day: "2026-12-02", km: 5.01, time_s: 1500, hr: 150, source: "strava" });
  assert.equal(maxHr, 170);
  assert.equal(parseDate("Dec 2, 2026, 11:26:06 AM"), "2026-12-02");
  assert.throws(() => parseActivities("a,b\n1,2\n"), /herken/);
});

test("a plain csv file is read, and logged runs win over Strava", async () => {
  const { runs } = await readExport(new Blob([DUTCH]));
  const merged = mergeRuns([run("2026-12-02", 5, 300, { feel: 4 })], runs);
  assert.equal(merged.length, 2);
  assert.equal(merged[1].feel, 4);
});

// ---------- backup ----------

test("a backup keeps valid data and drops everything else", () => {
  const state = runner();
  state.runs[0].note = "<img src=x>";
  state.runs.push({ day: "<b>", km: 5, time_s: 1500 });
  state.profile.goal = "<script>";
  const clean = cleanState(JSON.parse(JSON.stringify(state)));
  assert.equal(clean.runs.length, state.runs.length - 1);
  assert.ok(!JSON.stringify(clean).includes("<"));
  assert.throws(() => cleanState({}), /geen back-up/);
  assert.throws(() => cleanState(null), /geen back-up/);
});

test("restoring a backup loses nothing", () => {
  const state = runner({ profile: { goal: "marathon", goalDate: "2027-04-18", gymDays: [2], longDay: 1, race: { km: 5, time_s: 1400, day: "2026-11-01" } } });
  Object.assign(state.runs.at(-1), { feel: 4, pain: true, plannedType: "easy" });
  state.checkins[TODAY] = "heavy";
  state.painClearedOn = TODAY;
  assert.deepEqual(cleanState(JSON.parse(JSON.stringify(state))), state);
});

test("averages become four typical weeks", () => {
  const runs = estimateRuns({ perWeek: 2, km: 5, time_s: 1900, lastDay: TODAY });
  assert.equal(runs.length, 8);
  assert.equal(runs.at(-1).day, TODAY);
  assert.equal(mergeRuns(runs, [run("2026-11-01", 4)]).length, 1);
});

test("the visit counter sends only a fixed screen name", () => {
  const url = new URL(visitUrl("https://x.goatcounter.com", "vandaag", "https://example.com/"));
  assert.deepEqual([...url.searchParams.keys()].sort(), ["p", "r", "rnd"]);
  assert.equal(url.searchParams.get("p"), "/vandaag");
  assert.equal(visitUrl("", "vandaag"), null);
  assert.equal(visitUrl("https://x.goatcounter.com", "iets anders"), null);
});
