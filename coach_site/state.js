// The runner's data: kept in this browser only, and checked when a backup is loaded.

import { addDays, emptyState } from "./engine.js";

const KEY = "loopcoach";
const DAY = /^\d{4}-\d{2}-\d{2}$/;
const isDay = (v) => typeof v === "string" && DAY.test(v) && !Number.isNaN(Date.parse(v));
const num = (v, min, max) => (typeof v === "number" && v >= min && v <= max ? v : null);
const days = (list) => (Array.isArray(list) ? [...new Set(list.filter((d) => Number.isInteger(d) && d >= 1 && d <= 7))] : []);

/** Copies only known fields with valid values, so a broken or tampered backup cannot do harm. */
export function cleanState(data) {
  const p = data?.profile;
  if (!p || !Array.isArray(data.runs) || !days(p.runDays).length || !isDay(data.startedOn)) {
    throw new Error("Dit is geen back-up van de loopcoach.");
  }
  const state = emptyState(data.startedOn);
  const race = p.race && num(p.race.km, 1, 100) && num(p.race.time_s, 120, 86400) && isDay(p.race.day)
    ? { km: p.race.km, time_s: p.race.time_s, day: p.race.day }
    : null;
  state.profile = {
    goal: ["fit", "10k", "marathon"].includes(p.goal) ? p.goal : "fit",
    goalDate: isDay(p.goalDate) ? p.goalDate : null,
    runDays: days(p.runDays),
    longDay: num(p.longDay, 1, 7),
    qualityDay: num(p.qualityDay, 1, 7),
    gymDays: days(p.gymDays),
    maxHr: num(p.maxHr, 100, 230),
    race,
  };
  state.runs = data.runs
    .filter((r) => r && isDay(r.day) && num(r.km, 0.1, 300) && num(r.time_s, 30, 200_000))
    .map((r) => {
      const run = { day: r.day, km: r.km, time_s: r.time_s, hr: num(r.hr, 40, 230), source: ["strava", "estimate"].includes(r.source) ? r.source : "log" };
      if (num(r.feel, 1, 5)) run.feel = r.feel;
      if (r.pain === true) run.pain = true;
      if (Number.isInteger(r.step) && r.step >= 0 && r.step <= 9) run.step = r.step;
      if (["easy", "long", "quality", "walkrun", "race", "rest"].includes(r.plannedType)) run.plannedType = r.plannedType;
      return run;
    })
    .sort((a, b) => a.day.localeCompare(b.day));
  for (const [day, value] of Object.entries(data.checkins ?? {})) {
    if (isDay(day) && ["heavy", "time", "pain", "sick"].includes(value)) state.checkins[day] = value;
  }
  state.painClearedOn = isDay(data.painClearedOn) ? data.painClearedOn : null;
  return state;
}

export function load() {
  try {
    const text = localStorage.getItem(KEY);
    return text ? cleanState(JSON.parse(text)) : null;
  } catch {
    return null;
  }
}

export function save(state) {
  localStorage.setItem(KEY, JSON.stringify(state));
}

export function clear() {
  localStorage.removeItem(KEY);
}

/** Four typical weeks for someone who enters averages instead of a Strava export. */
export function estimateRuns({ perWeek, km, time_s, lastDay }) {
  const runs = [];
  for (let week = 0; week < 4; week++) {
    for (let i = 0; i < perWeek; i++) {
      runs.push({ day: addDays(lastDay, -7 * week - Math.floor((i * 7) / perWeek)), km, time_s, hr: null, source: "estimate" });
    }
  }
  return runs.sort((a, b) => a.day.localeCompare(b.day));
}
