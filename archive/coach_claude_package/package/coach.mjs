// Command line for the Claude package; uses the same rules as the website.
import fs from "node:fs";
import { parseArgs } from "node:util";
import * as coach from "./engine.js";
import { cleanState, estimateRuns } from "./state.js";
import { parseActivities } from "./strava.js";

const text = { type: "string" };
const { values: o, positionals: [command, file] } = parseArgs({
  allowPositionals: true,
  options: {
    date: text, for: text, days: text, goal: text, "goal-date": text, "max-hr": text, gym: text, strava: text,
    "per-week": text, km: text, time: text, last: text, as: text, feel: text, hr: text, pain: { type: "boolean" },
  },
});

function stop(message) {
  console.error(message);
  process.exit(1);
}
const isDay = (v) => /^\d{4}-\d{2}-\d{2}$/.test(v ?? "");
const number = (name, min, max) => {
  const value = Number(String(o[name] ?? "").replace(",", "."));
  if (o[name] === undefined || !(value >= min && value <= max)) stop(`--${name} must be between ${min} and ${max}`);
  return value;
};
const time = () => coach.parseTime(o.time ?? "") || stop("--time must look like 42:30");
const dayList = (value) => (value ? value.split(",").map(Number) : []);
const read = () => cleanState(JSON.parse(fs.readFileSync(file, "utf8")));
const write = (state) => fs.writeFileSync(file, JSON.stringify(cleanState(state)));

if (!file || !isDay(o.date)) stop("Usage: coach.mjs <command> <data.json> --date YYYY-MM-DD");
const now = o.date;

function show(state, day) {
  const { segments, ...session } = coach.planSession(state, day, now);
  return { date: day, weekday: coach.DAY_NAMES[coach.weekday(day)], ...session };
}

const commands = {
  start() {
    const state = coach.emptyState(now);
    let maxHr = o["max-hr"] ? number("max-hr", 120, 230) : null;
    if (o.strava) {
      const found = parseActivities(fs.readFileSync(o.strava, "utf8"));
      state.runs = found.runs;
      maxHr ??= found.maxHr;
    } else if (o["per-week"]) {
      if (!isDay(o.last)) stop("--last must be YYYY-MM-DD");
      state.runs = estimateRuns({ perWeek: number("per-week", 1, 7), km: number("km", 0.5, 60), time_s: time(), lastDay: o.last });
    }
    Object.assign(state.profile, { runDays: dayList(o.days), goal: o.goal, goalDate: o["goal-date"] ?? null, gymDays: dayList(o.gym), maxHr });
    write(state);
    return { runs: state.runs.length, maxHr, advice: coach.goalAdvice(state, now), next: show(state, coach.nextRunDay(state, now)) };
  },
  plan() {
    const state = read();
    return { session: show(state, o.for ?? now), advice: coach.goalAdvice(state, now), nextRunDay: coach.nextRunDay(state, coach.addDays(o.for ?? now, 1)) };
  },
  checkin() {
    if (!["heavy", "time", "sick", "pain"].includes(o.as)) stop("--as must be heavy, time, sick or pain");
    const state = read();
    state.checkins[now] = o.as;
    if (o.as === "pain") state.painClearedOn = null;
    write(state);
    return show(state, now);
  },
  log() {
    const state = read();
    const planned = coach.planSession(state, now);
    const run = { day: now, km: number("km", 0.1, 200), time_s: time(), feel: number("feel", 1, 5), hr: o.hr ? number("hr", 40, 230) : null, source: "log", plannedType: planned.type };
    if (planned.type === "walkrun") run.step = planned.step;
    if (o.pain) {
      run.pain = true;
      state.painClearedOn = null;
    }
    state.runs = [...state.runs.filter((r) => r.day !== now), run];
    write(state);
    return { saved: run, planned: { title: planned.title, km: planned.km }, next: show(state, coach.nextRunDay(state, coach.addDays(now, 1))) };
  },
  "pain-gone"() {
    const state = read();
    state.painClearedOn = now;
    write(state);
    return show(state, now);
  },
  progress() {
    const state = read();
    return { ...coach.progress(state, now), weeks: coach.weeklyKm(state.runs, now) };
  },
};

if (!commands[command]) stop(`Unknown command. Use: ${Object.keys(commands).join(", ")}`);
console.log(JSON.stringify(commands[command](), null, 2));
