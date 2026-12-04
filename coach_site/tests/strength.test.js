import assert from "node:assert/strict";
import test from "node:test";
import { addDays, emptyState } from "../engine.js";
import { cleanState } from "../state.js";
import * as s from "../strength.js";

const TODAY = "2026-12-04"; // Friday
const OWN = [["legpress", 120, 10], ["rdl", 60, 8], ["bench", 60, 8], ["row", 50, 10], ["pulldown", 55, 10], ["dbshoulder", 16, 10]]
  .map(([id, weight, reps]) => ({ id, weight, reps }));

/** A fictional gym member; runDays only when they also run. */
function member({ goal = "muscle", days = [1, 3, 5], minutes = 60, exercises = OWN, runDays = [] } = {}) {
  const state = emptyState(TODAY);
  Object.assign(state.profile, { runDays, longDay: 1, qualityDay: 3 });
  state.strength = { startedOn: TODAY, goal, days, minutes, exercises: [...exercises] };
  return state;
}
const find = (session, id) => session.items.find((i) => i.id === id);
function train(state, from, days, edits = {}) {
  for (let d = from; d < addDays(from, days); d = addDays(d, 1)) {
    const session = s.planLift(state, d);
    if (session.items.length) state.lifts.push(s.liftEntry(session, d, edits));
  }
}

test("someone's own weights are the starting point", () => {
  const bench = find(s.planLift(member(), TODAY), "bench");
  assert.deepEqual([bench.sets, bench.reps, bench.weight], [3, 8, 60]);
});

test("a heavier goal converts the weight, at most 25% up", () => {
  const press = find(s.planLift(member({ goal: "strength" }), TODAY), "legpress");
  assert.equal(press.reps, 3);
  assert.ok(press.weight > 120 && press.weight <= 150);
});

test("one step a week, or at once after doing more or calling it too light", () => {
  const next = (edits, easy) => {
    const state = member();
    state.lifts.push({ ...s.liftEntry(s.planLift(state, TODAY), TODAY, edits), ...(easy && { easy }) });
    return (date) => find(s.planLift(state, date), "bench").reps;
  };
  assert.equal(next({})("2026-12-07"), 8);
  assert.equal(next({})("2026-12-11"), 9);
  assert.equal(next({ bench: { reps: 10 } })("2026-12-07"), 11);
  assert.equal(next({}, true)("2026-12-07"), 9);
});

test("learns from a miss: same weight first, 10% lighter after two sessions below the range", () => {
  const state = member();
  state.lifts.push(s.liftEntry(s.planLift(state, TODAY), TODAY, { bench: { reps: 6 } }));
  assert.equal(find(s.planLift(state, "2026-12-07"), "bench").weight, 60);
  state.lifts.push(s.liftEntry(s.planLift(state, "2026-12-07"), "2026-12-07", { bench: { reps: 6 } }));
  assert.equal(find(s.planLift(state, "2026-12-09"), "bench").weight, 52.5);
});

test("half a year of successful training stays realistic", () => {
  const state = member();
  train(state, TODAY, 182);
  const bench = s.lastResult(state, "bench");
  assert.ok(bench.weight >= 67.5 && bench.weight <= 80, `bench ${bench.weight}`);
});

test("every setup reaches the minimum sets for legs, chest and back, within the time", () => {
  for (const goal of Object.keys(s.GOALS)) {
    for (const days of [[2, 5], [1, 3, 5], [1, 2, 4, 5], [1, 2, 3, 4, 5, 6]]) {
      for (const minutes of [30, 45, 60, 75, 90]) {
        const state = member({ goal, days, minutes });
        const sets = s.weeklySets(state, TODAY);
        for (const muscle of ["benen voor", "benen achter", "borst", "rug"]) assert.ok(sets[muscle] >= 4, `${goal} ${days} ${minutes} ${muscle}: ${sets[muscle]}`);
        for (let i = 0; i < 7; i++) assert.ok(s.planLift(state, addDays(TODAY, i)).minutes <= minutes + 5, `${goal} ${days} ${minutes}: ${s.planLift(state, addDays(TODAY, i)).minutes}`);
      }
    }
  }
});

test("no heavy legs the day before the hard or long run", () => {
  const state = member({ days: [2, 4, 6], runDays: [1, 3, 5, 7] });
  assert.ok(s.planLift(state, "2026-12-08").items.every((i) => !s.isLeg(s.exercise(i.id))));
  assert.ok(s.planLift(state, "2026-12-10").items.some((i) => s.isLeg(s.exercise(i.id))));
});

test("legs get one normal session a week, whatever the running days are", () => {
  for (const days of [[2], [7], [2, 7], [2, 4, 7], [1, 2, 4, 5], [1, 2, 3, 4, 5, 6, 7]]) {
    const state = member({ days, runDays: [1, 3, 5, 7] });
    const week = [0, 1, 2, 3, 4, 5, 6].flatMap((i) => s.planLift(state, addDays(TODAY, i)).items);
    assert.ok(week.some((i) => !i.light && s.exercise(i.id).pattern === "squat"), String(days));
  }
});

test("after a break lighter, then back to the old weight within weeks", () => {
  const state = member();
  train(state, TODAY, 28);
  const old = s.lastResult(state, "bench").weight;
  const back = addDays(TODAY, 28 + 28);
  assert.ok(find(s.planLift(state, back), "bench").weight < old);
  train(state, back, 21);
  assert.ok(s.lastResult(state, "bench").weight >= old);
});

test("tired, ill and pain change the session, but a light day does not lower later weights", () => {
  const state = member();
  state.checkins[TODAY] = "heavy";
  const light = s.planLift(state, TODAY);
  assert.ok(find(light, "bench").weight < 60);
  state.lifts.push(s.liftEntry(light, TODAY));
  assert.equal(find(s.planLift(state, "2026-12-07"), "bench").weight, 60);
  state.checkins["2026-12-07"] = "sick";
  assert.equal(s.planLift(state, "2026-12-07").items.length, 0);
  state.sore.bench = TODAY;
  assert.ok(s.planLift(state, "2026-12-09").items.every((i) => s.exercise(i.id).pattern !== "hpush"));
});

test("a new exercise without a weight can be ticked off and is asked again", () => {
  const state = member({ exercises: [] });
  const session = s.planLift(state, TODAY);
  assert.equal(session.items[0].weight, null);
  state.lifts.push(s.liftEntry(session, TODAY, { [session.items[1].id]: { weight: 30 } }));
  const next = s.planLift(state, "2026-12-07");
  assert.equal(find(next, session.items[0].id).weight, null);
  assert.equal(find(next, session.items[1].id).weight, 30);
  assert.equal(s.liftProgress(state, TODAY).rows.length, 1);
});

test("asks once about a missed answer", () => {
  const state = member();
  assert.equal(s.unanswered(state, TODAY), null);
  assert.equal(s.unanswered(state, "2026-12-05"), TODAY);
  state.liftAnswered = TODAY;
  assert.equal(s.unanswered(state, "2026-12-05"), null);
});

test("backups: old running backups still load, strength data survives, nonsense is dropped", () => {
  const old = emptyState(TODAY);
  for (const key of ["strength", "lifts", "sore", "liftAnswered"]) delete old[key];
  assert.equal(cleanState(old).strength, null);

  const state = member();
  train(state, TODAY, 7);
  state.lifts[0].easy = true;
  state.sore.bench = TODAY;
  assert.deepEqual(cleanState(JSON.parse(JSON.stringify(state))), state);

  state.lifts.push({ day: TODAY, type: "full", items: [{ id: "<img>", sets: 3, reps: 8, target: 8, lo: 8, hi: 12, weight: 10 }] });
  state.strength.exercises.push({ id: "constructor", weight: 1, reps: 1 });
  state.sore["<b>"] = TODAY;
  const clean = cleanState(state);
  assert.ok(!JSON.stringify(clean).includes("<"));
  assert.equal(clean.strength.exercises.length, OWN.length);
});
