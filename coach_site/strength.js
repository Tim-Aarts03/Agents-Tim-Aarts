// Strength coach rules: pure functions, no AI, no network, no storage.
// Sources for the numbers: knowledge/strength_principles.md

import { addDays, daysBetween, formatKm, painActive, weekday, weekRoles } from "./engine.js";

// step = smallest usual weight increase in kg; main = muscles that count a full set, help = half a set.
const E = (id, name, pattern, step, main, help, cue, extra = {}) => ({ id, name, pattern, step, main, help, cue, ...extra });
export const EXERCISES = [
  E("legpress", "Beenpers", "squat", 5, ["benen voor", "billen"], [], "Zak zo diep als je onderrug plat blijft. Duw met je hele voet."),
  E("squat", "Squat met stang", "squat", 2.5, ["benen voor", "billen"], ["onderrug"], "Zak tot je bovenbenen vlak zijn of dieper, borst omhoog."),
  E("goblet", "Goblet squat", "squat", 2, ["benen voor", "billen"], [], "Houd de dumbbell tegen je borst en zak recht naar beneden."),
  E("splitsquat", "Split squat met dumbbells", "squat", 2, ["benen voor", "billen"], [], "Een been voor, zak recht omlaag. Tel de herhalingen per been.", { each: true }),
  E("rdl", "Romanian deadlift", "hinge", 2.5, ["benen achter", "billen"], ["onderrug"], "Duw je heupen naar achter, rug recht, stang dicht langs je benen."),
  E("deadlift", "Deadlift", "hinge", 2.5, ["benen achter", "billen"], ["onderrug", "rug"], "Rug recht, stang tegen je schenen, duw de vloer weg."),
  E("hipthrust", "Hip thrust", "hinge", 2.5, ["billen"], ["benen achter"], "Schouders op de bank, duw je heupen omhoog tot je lichaam recht is."),
  E("legcurl", "Leg curl", "legcurl", 2.5, ["benen achter"], [], "Buig rustig en laat langzaam terugkomen."),
  E("legextension", "Leg extension", "legextension", 2.5, ["benen voor"], [], "Strek helemaal en laat langzaam zakken."),
  E("calf", "Kuiten heffen", "calf", 5, ["kuiten"], [], "Zak diep met je hakken en kom helemaal omhoog."),
  E("bench", "Bankdrukken met stang", "hpush", 2.5, ["borst"], ["schouders", "triceps"], "Schouderbladen naar achter, stang naar het midden van je borst."),
  E("dbbench", "Bankdrukken met dumbbells", "hpush", 2, ["borst"], ["schouders", "triceps"], "Zak tot naast je borst en duw omhoog.", { each: true }),
  E("chestpress", "Chest press machine", "hpush", 2.5, ["borst"], ["schouders", "triceps"], "Handvatten op borsthoogte, schouders laag houden."),
  E("shoulderpress", "Shoulder press machine", "vpush", 2.5, ["schouders"], ["triceps"], "Duw omhoog zonder je onderrug hol te trekken."),
  E("dbshoulder", "Shoulder press met dumbbells", "vpush", 2, ["schouders"], ["triceps"], "Start naast je oren en duw recht omhoog.", { each: true }),
  E("row", "Roeien met kabel", "hpull", 2.5, ["rug"], ["biceps"], "Trek naar je buik en knijp je schouderbladen samen."),
  E("dbrow", "Roeien met dumbbell", "hpull", 2, ["rug"], ["biceps"], "Steun op een bank en trek de dumbbell naar je heup. Tel per arm.", { each: true }),
  E("pulldown", "Lat pulldown", "vpull", 2.5, ["rug"], ["biceps"], "Trek de stang naar je bovenborst, ellebogen omlaag."),
  E("pullup", "Optrekken", "vpull", 2.5, ["rug"], ["biceps"], "Vul alleen extra gewicht in. Zonder gewicht is dat 0.", { body: true }),
  E("lateral", "Zijwaarts heffen", "lateral", 1, ["schouders"], [], "Licht gebogen armen, tot schouderhoogte.", { each: true }),
  E("curl", "Biceps curl", "biceps", 1, ["biceps"], [], "Ellebogen blijven naast je lichaam.", { each: true }),
  E("pushdown", "Triceps pushdown", "triceps", 2.5, ["triceps"], [], "Ellebogen naast je lichaam, strek helemaal."),
  E("crunch", "Buikspieren met kabel", "core", 2.5, ["buik"], [], "Rol je bovenlichaam op, trek niet met je armen."),
];
const BY_ID = Object.fromEntries(EXERCISES.map((x) => [x.id, x]));
export const exercise = (id) => (Object.hasOwn(BY_ID, id) ? BY_ID[id] : undefined);

const LEGS = ["squat", "hinge", "legcurl", "legextension", "calf"];
const BIG = ["squat", "hinge", "hpush", "vpush", "hpull", "vpull"];
export const isLeg = (x) => LEGS.includes(x.pattern);
const DEFAULTS = {
  squat: ["legpress", "goblet"], hinge: ["rdl", "hipthrust"], hpush: ["chestpress", "dbbench"], vpush: ["shoulderpress"], hpull: ["row"], vpull: ["pulldown"],
  legcurl: ["legcurl"], legextension: ["legextension"], calf: ["calf"], lateral: ["lateral"], biceps: ["curl"], triceps: ["pushdown"], core: ["crunch"],
};

// Two versions of each session, so every pattern gets its turn early in the session.
const TEMPLATES = {
  full: {
    title: "Hele lichaam",
    versions: [
      ["squat", "hpush", "hpull", "hinge", "vpush", "vpull", "core", "biceps", "triceps", "calf"],
      ["hinge", "vpull", "hpush", "squat", "hpull", "vpush", "core", "lateral", "calf", "triceps"],
    ],
  },
  upper: {
    title: "Bovenlichaam",
    versions: [
      ["hpush", "hpull", "vpush", "vpull", "hpush", "biceps", "triceps", "lateral", "core"],
      ["vpull", "hpush", "hpull", "vpush", "hpush", "triceps", "biceps", "lateral", "core"],
    ],
  },
  lower: {
    title: "Benen en buik",
    versions: [
      ["squat", "hinge", "legcurl", "legextension", "calf", "core"],
      ["hinge", "squat", "legextension", "legcurl", "core", "calf"],
    ],
  },
};

export const GOALS = { strength: "Sterker worden", muscle: "Spiergroei", running: "Sterker voor hardlopen", fit: "Fit blijven" };

const NOVICE_SESSIONS = 8;
const isNovice = (state) => !state.strength.exercises.length && state.lifts.length < NOVICE_SESSIONS;

/** Sets, repetitions, reserve and rest for one exercise under one goal. */
export function scheme(goal, x, novice = false) {
  const big = BIG.includes(x.pattern);
  const heavy = big && !novice && (goal === "strength" || (goal === "running" && isLeg(x)));
  if (heavy) return { sets: 3, lo: 3, hi: 6, reserve: 2, rest: 180 };
  if (goal === "muscle") return { sets: 3, lo: big ? 8 : 10, hi: big ? 12 : 15, reserve: novice ? 2 : 1, rest: 90 };
  return { sets: goal === "fit" ? 3 : 2, lo: big ? 8 : 10, hi: big ? 12 : 15, reserve: 2, rest: 90 };
}

// ---------- week layout ----------

/** Session type per gym day; legs stay away from the day before a hard or long run. */
export function weekPlan(state) {
  const days = [...state.strength.days].sort((a, b) => a - b);
  const roles = weekRoles(state.profile);
  const tomorrow = (d) => roles[(d % 7) + 1];
  let blocked = days.filter((d) => ["quality", "long"].includes(tomorrow(d)));
  // Legs need one normal session a week; the day before the (slow) long run is then the best choice.
  if (blocked.length === days.length) {
    const legDay = blocked.find((d) => tomorrow(d) === "long") ?? blocked[0];
    blocked = blocked.filter((d) => d !== legDay);
  }
  const free = days.filter((d) => !blocked.includes(d));
  const plan = {};
  let previousLower = false;
  for (const d of days) {
    if (blocked.includes(d)) {
      plan[d] = free.length >= 2 ? { type: "upper" } : { type: days.length >= 4 ? "upper" : "full", lightLegs: true };
      previousLower = false;
    } else if (days.length <= 3) plan[d] = { type: "full" };
    else {
      plan[d] = { type: previousLower ? "upper" : "lower" };
      previousLower = !previousLower;
    }
  }
  return plan;
}

// ---------- weights and progression ----------

const floorTo = (value, step) => Math.max(step, Math.floor(value / step + 1e-9) * step);

/** A weight for another repetition range, from an estimated maximum (Epley). */
function convert(weight, reps, s, x) {
  if (!weight) return { weight, reps: Math.min(Math.max(reps, s.lo), s.hi) };
  const max = weight * (1 + reps / 30);
  const target = Math.min(max / (1 + (s.lo + s.reserve) / 30), weight * 1.25);
  return { weight: floorTo(target, x.step), reps: s.lo };
}

const within = (reps, s) => reps >= s.lo && reps <= s.hi;
const sameRange = (log, s) => log.lo === s.lo && log.hi === s.hi;

/** All serious results of one exercise, oldest first. Deliberately light sessions do not count. */
function results(state, id, before) {
  return state.lifts.filter((l) => l.day < before)
    .flatMap((l) => l.items.filter((i) => i.id === id && !i.light && i.weight !== null).map((i) => ({ ...i, day: l.day, easy: l.easy })))
    .sort((a, b) => a.day.localeCompare(b.day));
}
export const lastResult = (state, id) => results(state, id, "9999").pop() ?? null;

function heavier(weight, x) {
  return Math.round((weight + x.step) * 100) / 100;
}

/** Weight and repetitions for next time, learned from what this person really did. */
export function nextTarget(state, x, s, date) {
  const logs = results(state, x.id, date);
  const last = logs[logs.length - 1];
  if (!last) {
    const own = state.strength.exercises.find((e) => e.id === x.id);
    if (!own || own.weight === null) return { weight: x.body ? 0 : null, reps: s.lo, note: "Nieuw: zoek een passend gewicht" };
    if (within(own.reps, s)) return { weight: own.weight, reps: own.reps, note: "Wat je nu ook doet" };
    return { ...convert(own.weight, own.reps, s, x), note: "Omgerekend naar je doel" };
  }
  if (!sameRange(last, s)) return { ...convert(last.weight, last.reps, s, x), note: "Omgerekend naar je doel" };

  const previous = logs[logs.length - 2];
  const hit = last.reps >= last.target;
  if (last.back && hit) {
    // Strength returns quickly after a break: climb back to the old weight in bigger steps.
    const old = Math.max(0, ...logs.filter((l) => !l.back && sameRange(l, s)).map((l) => l.weight));
    if (last.weight < old) return { weight: Math.min(old, Math.max(heavier(last.weight, x), floorTo(last.weight * 1.1, x.step))), reps: s.lo, back: true, note: "Terug naar je oude gewicht" };
  }
  if (!hit) {
    const failedTwice = last.reps < s.lo && previous && previous.reps < s.lo && previous.weight <= last.weight;
    if (failedTwice && last.weight) return { weight: floorTo(last.weight * 0.9, x.step), reps: s.lo, note: "Iets lichter, dit was twee keer te zwaar" };
    return { weight: last.weight, reps: Math.max(s.lo, Math.min(last.target, last.reps + 1)), note: "Zelfde gewicht, nog een keer proberen" };
  }
  // One step a week keeps the pace realistic for months; doing more than asked earns the next step at once.
  const same = (l) => l.weight === last.weight && l.target === last.target && sameRange(l, s);
  let first = logs.length - 1;
  while (first > 0 && same(logs[first - 1])) first--;
  const eager = last.easy || last.reps > last.target;
  if (!eager && daysBetween(logs[first].day, date) < 7) return { weight: last.weight, reps: last.target, note: "Zelfde als vorige keer" };

  // A step above 10% is too big at once: earn it with extra repetitions first.
  const top = last.weight && x.step / last.weight <= 0.1 ? s.hi : s.hi + 3;
  if (last.reps >= top) return { weight: heavier(last.weight, x), reps: s.lo, note: `${formatKm(x.step)} kg erbij` };
  return { weight: last.weight, reps: last.reps + 1, note: "1 herhaling meer" };
}

const breakFactor = (days) => (days >= 70 ? 0.7 : days >= 28 ? 0.8 : days >= 14 ? 0.9 : 1);

// ---------- the session ----------

const minutesFor = (item, paired) => (item.sets * (0.75 + item.rest / 60)) * (paired ? 0.65 : 1) + 1;

function pickExercise(state, pattern, version, used) {
  const free = (x) => x.pattern === pattern && !used.includes(x.id);
  const own = state.strength.exercises.map((e) => BY_ID[e.id]).filter(free);
  if (own.length) return own[version % own.length];
  return DEFAULTS[pattern].map((id) => BY_ID[id]).find(free);
}

const restDay = (title, why) => ({ type: "rest", title, why, items: [], minutes: 0, notes: [] });

/** The strength session for `date`, using everything known on `today`. Same data, same session. */
export function planLift(state, date, today = date) {
  const { strength } = state;
  const day = weekPlan(state)[weekday(date)];
  const checkin = state.checkins[date];
  if (!day) return restDay("Rustdag", "Vandaag hoef je niet naar de sportschool. Je spieren groeien als je rust.");
  if (checkin === "sick") return restDay("Rust, je bent ziek", "Sla deze training over. Je hoeft hem niet in te halen.");

  const done = state.lifts.filter((l) => l.day < date);
  let version = done.filter((l) => l.type === day.type).length;
  for (let d = today; d < date; d = addDays(d, 1)) {
    if (weekPlan(state)[weekday(d)]?.type === day.type && !done.some((l) => l.day === d)) version++;
  }
  const template = TEMPLATES[day.type];
  const novice = isNovice(state);
  const gap = done.length ? daysBetween(done.reduce((m, l) => (l.day > m ? l.day : m), ""), today) : 0;
  const factor = breakFactor(gap);
  const tired = checkin === "heavy";
  const legPain = painActive(state, today);
  const notes = [];
  const painful = new Set(Object.keys(state.sore).map((id) => BY_ID[id].pattern));

  let patterns = template.versions[version % 2];
  if (legPain) {
    patterns = patterns.filter((p) => !LEGS.includes(p));
    notes.push("Je gaf bij hardlopen pijn aan. Daarom vandaag geen beenoefeningen.");
  }
  const available = checkin === "time" ? Math.min(30, strength.minutes) : strength.minutes;
  const paired = available <= 45 && strength.goal !== "strength";
  let used = 5; // warm-up
  const items = [];
  for (const pattern of patterns) {
    const x = pickExercise(state, pattern, version, items.map((i) => i.id));
    if (!x || painful.has(pattern)) continue;
    const s = scheme(strength.goal, x, novice);
    const light = tired || (day.lightLegs && isLeg(x));
    const item = { id: x.id, name: x.name, ...s, ...nextTarget(state, x, s, date) };
    // The first four cover legs, push and pull: they always fit, if needed with fewer sets and less rest.
    const essential = items.length < 4;
    if (available <= 45) item.rest = Math.min(item.rest, 120);
    if (light || factor < 1 || (essential && available <= 30)) item.sets = 2;
    if (light && item.weight) {
      Object.assign(item, { weight: floorTo(item.weight * 0.8, x.step), reps: s.lo, light: true, note: tired ? "Lichter, omdat je moe bent" : "Licht, want morgen is een zware looptraining" });
    } else if (factor < 1 && item.weight) {
      Object.assign(item, { weight: floorTo(item.weight * factor, x.step), reps: s.lo, back: true, note: "Lichter na je pauze" });
    }
    const cost = minutesFor(item, paired);
    if (!essential && used + cost > available) continue;
    used += cost;
    item.target = item.reps;
    items.push(item);
  }

  let why;
  if (factor < 1) why = `Welkom terug. Je trainde ${gap} dagen niet, dus je begint lichter. Je kracht komt snel terug.`;
  else if (tired) why = "Je bent moe, dus vandaag lichter en korter.";
  else if (checkin === "time") why = "Weinig tijd, dus alleen de belangrijkste oefeningen.";
  else if (novice) why = "Leer eerst de bewegingen. Daarna worden de gewichten zwaarder.";
  else if (day.type === "upper" && weekRoles(state.profile)[(weekday(date) % 7) + 1] && strength.days.length <= 3) why = "Geen benen vandaag, want morgen is een zware of lange looptraining.";
  else why = { strength: "Zwaar en weinig herhalingen. Neem de tijd tussen je sets.", muscle: "Genoeg sets met een stevig gewicht: daar groeien je spieren van.", running: "Sterke benen maken je hardlopen zuiniger.", fit: "Je hele week telt. Regelmaat is belangrijker dan zwaar." }[strength.goal];
  return { type: day.type, title: template.title, why, items, paired, minutes: Math.round(used / 5) * 5, notes };
}

// ---------- logging ----------

/** Turns a planned session plus someone's changes into a log entry. */
export function liftEntry(session, day, edits = {}) {
  const items = session.items.filter((i) => !edits[i.id]?.skip && !edits[i.id]?.sore).map((i) => {
    const e = edits[i.id] ?? {};
    const item = { id: i.id, sets: i.sets, weight: e.weight ?? i.weight, reps: e.reps ?? i.reps, target: i.target, lo: i.lo, hi: i.hi };
    if (i.light) item.light = true;
    if (i.back) item.back = true;
    return item;
  });
  return { day, type: session.type, items };
}

/** The last gym day that passed without an answer, at most a week ago. */
export function unanswered(state, today) {
  const plan = weekPlan(state);
  for (let d = addDays(today, -1); d > addDays(today, -7) && d >= state.strength.startedOn; d = addDays(d, -1)) {
    if (state.lifts.some((l) => l.day >= d) || state.liftAnswered >= d) return null;
    if (plan[weekday(d)] && state.checkins[d] !== "sick") return d;
  }
  return null;
}

// ---------- progress ----------

/** Follows the plan for some weeks, as if every session succeeds. */
export function forecast(state, today, weeks = 4) {
  const test = { ...state, lifts: [...state.lifts], checkins: {} };
  const start = test.lifts.some((l) => l.day === today) ? addDays(today, 1) : today;
  for (let d = start; d < addDays(today, weeks * 7); d = addDays(d, 1)) {
    const session = planLift(test, d);
    session.items = session.items.filter((i) => i.weight !== null);
    if (session.items.length) test.lifts.push(liftEntry(session, d));
  }
  return test.lifts;
}

export function liftProgress(state, today) {
  const ids = [...new Set(state.lifts.flatMap((l) => l.items.map((i) => i.id)))];
  const ahead = forecast(state, today);
  const rows = ids.map((id) => {
    const own = results(state, id, addDays(today, 1));
    return own.length ? { id, name: BY_ID[id].name, first: own[0], now: own[own.length - 1], later: lastResult({ lifts: ahead }, id) } : null;
  }).filter(Boolean);
  return { rows, sets: weeklySets(state, today) };
}

/** Sets per muscle group in the coming seven days; a helping muscle counts half. */
export function weeklySets(state, today) {
  const total = {};
  for (let i = 0; i < 7; i++) {
    for (const item of planLift(state, addDays(today, i), today).items) {
      const x = BY_ID[item.id];
      for (const m of x.main) total[m] = (total[m] ?? 0) + item.sets;
      for (const m of x.help) total[m] = (total[m] ?? 0) + item.sets / 2;
    }
  }
  return total;
}
