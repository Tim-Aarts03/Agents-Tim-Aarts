import assert from "node:assert/strict";
import test from "node:test";
import { addDays, emptyState } from "../engine.js";
import { cleanState } from "../state.js";
import { EXERCISES, exercise } from "../exercises.js";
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

test("rounding a light weight down is made up for with repetitions", () => {
  const state = member({ goal: "strength", exercises: [{ id: "legpress", weight: 30, reps: 10 }] });
  const press = find(s.planLift(state, TODAY), "legpress");
  assert.deepEqual([press.weight, press.reps], [30, 6]);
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

test("an hour holds a realistic number of exercises", () => {
  for (const goal of Object.keys(s.GOALS)) {
    for (const days of [[2, 5], [1, 2, 4, 5]]) {
      const state = member({ goal, days, minutes: 60 });
      for (let i = 0; i < 7; i++) {
        const { items } = s.planLift(state, addDays(TODAY, i));
        assert.ok(!items.length || (items.length >= 4 && items.length <= 6), `${goal} ${days}: ${items.length}`);
      }
    }
  }
});

test("after a deadlift one pull is enough, a leg curl day has two", () => {
  const ids = ["squat", "deadlift", "legcurl", "legextension", "dbbench", "machinerow", "pullup", "crunch"];
  const state = member({ days: [2, 4, 6], minutes: 90, exercises: ids.map((id) => ({ id, weight: 40, reps: 10 })) });
  train(state, TODAY, 21);
  for (const l of state.lifts) {
    const patterns = l.items.map((i) => exercise(i.id).pattern);
    const pulls = patterns.filter((p) => ["hpull", "vpull"].includes(p)).length;
    assert.equal(pulls, patterns.includes("hinge") ? 1 : 2, patterns.join());
  }
});

test("a session without pairs suggests one pair to save time", () => {
  const session = s.planLift(member({ minutes: 60 }), TODAY);
  assert.ok(!session.paired && session.notes.some((n) => n.includes("om en om")));
  assert.ok(!s.planLift(member({ minutes: 30 }), TODAY).notes.some((n) => n.includes("om en om")));
});

test("no heavy legs the day before the hard or long run", () => {
  const state = member({ days: [2, 4, 6], runDays: [1, 3, 5, 7] });
  assert.ok(s.planLift(state, "2026-12-08").items.every((i) => !s.isLeg(exercise(i.id))));
  assert.ok(s.planLift(state, "2026-12-10").items.some((i) => s.isLeg(exercise(i.id))));
});

test("legs get one normal session a week, whatever the running days are", () => {
  for (const days of [[2], [7], [2, 7], [2, 4, 7], [1, 2, 4, 5], [1, 2, 3, 4, 5, 6, 7]]) {
    const state = member({ days, runDays: [1, 3, 5, 7] });
    const week = [0, 1, 2, 3, 4, 5, 6].flatMap((i) => s.planLift(state, addDays(TODAY, i)).items);
    assert.ok(week.some((i) => !i.light && exercise(i.id).pattern === "squat"), String(days));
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
  assert.ok(s.planLift(state, "2026-12-09").items.every((i) => exercise(i.id).pattern !== "hpush"));
});

test("a new exercise without a weight can be ticked off and is asked again", () => {
  const state = member({ exercises: [] });
  const session = s.planLift(state, TODAY);
  assert.equal(find(session, "chestpress").weight, null);
  state.lifts.push(s.liftEntry(session, TODAY, { row: { weight: 30 } }));
  const next = s.planLift(state, "2026-12-07");
  assert.equal(find(next, "chestpress").weight, null);
  assert.equal(find(next, "row").weight, 30);
  assert.equal(s.liftProgress(state, TODAY).rows.length, 1);
});

test("a long list is a menu: the week trains the muscle groups, not every exercise", () => {
  const ids = ["squat", "legpress", "legextension", "deadlift", "legcurl", "hipthrust", "calf", "bench", "inclinedb", "cablefly", "ohp", "lateral",
    "facepull", "barbellrow", "pulldown", "pullup", "curl", "hammercurl", "pushdown", "plank", "legraise"];
  for (const goal of Object.keys(s.GOALS)) {
    for (const days of [[1, 3, 5], [1, 2, 4, 5]]) {
      const state = member({ goal, days, exercises: ids.map((id) => ({ id, weight: exercise(id).body ? 0 : 40, reps: 10 })) });
      train(state, TODAY, 28);
      const used = state.lifts.flatMap((l) => l.items.map((i) => i.id));
      // Only own exercises, and every big muscle group gets work each week.
      assert.deepEqual(used.filter((id) => !ids.includes(id)), [], `${goal} ${days}`);
      const sets = s.weeklySets(state, addDays(TODAY, 28));
      for (const m of ["benen voor", "benen achter", "billen", "borst", "rug"]) assert.ok(sets[m] >= 4, `${goal} ${days} ${m}: ${sets[m]}`);
      // Compound lifts lead: most exercises in the plan train several muscles at once.
      const compound = used.filter((id) => ["squat", "hinge", "glute", "hpush", "vpush", "hpull", "vpull"].includes(exercise(id).pattern));
      assert.ok(compound.length / used.length >= 0.55, `${goal} ${days}: ${compound.length} of ${used.length}`);
    }
  }
});

test("each movement keeps its exercise for a block of six weeks, then switches", () => {
  const ids = ["squat", "legpress", "deadlift", "legcurl", "legextension", "bench", "inclinedb", "barbellrow", "pullup"];
  const state = member({ days: [1, 3, 5], exercises: ids.map((id) => ({ id, weight: 40, reps: 10 })) });
  train(state, TODAY, 84);
  const squats = (from, to) => new Set(state.lifts.filter((l) => l.day >= from && l.day < to).flatMap((l) => l.items.map((i) => i.id)).filter((id) => exercise(id).pattern === "squat"));
  assert.equal(squats(TODAY, addDays(TODAY, 42)).size, 1);
  assert.notDeepEqual([...squats(TODAY, addDays(TODAY, 42))], [...squats(addDays(TODAY, 42), addDays(TODAY, 84))]);
});

test("squat and deadlift never share a full body day, and both come back every week", () => {
  for (const goal of Object.keys(s.GOALS)) {
    const state = member({ goal, days: [1, 4], minutes: 90 });
    train(state, TODAY, 28);
    const heavy = state.lifts.map((l) => l.items.map((i) => exercise(i.id).pattern).filter((p) => ["squat", "hinge"].includes(p)));
    assert.ok(heavy.every((list) => list.length === 1), goal);
    assert.ok(heavy.slice(1).every(([p], i) => p !== heavy[i][0]), goal);
  }
});

test("a full body day is never mostly legs", () => {
  const ids = ["squat", "legextension", "deadlift", "legcurl", "dbbench", "inclinedb", "machinerow", "tbar", "pullup", "floorcrunch", "situp"];
  const state = member({ days: [2, 4, 6], exercises: ids.map((id) => ({ id, weight: exercise(id).body ? 0 : 50, reps: 12 })) });
  train(state, TODAY, 28);
  for (const lift of state.lifts) {
    const legs = lift.items.filter((i) => s.isLeg(exercise(i.id))).length;
    assert.ok(legs <= lift.items.length / 2, `${lift.day}: ${legs} of ${lift.items.length}`);
    const patterns = lift.items.map((i) => exercise(i.id).pattern);
    assert.equal(new Set(patterns).size, patterns.length, `${lift.day}: two exercises for one movement`);
    assert.ok(!(patterns.includes("squat") && patterns.includes("legextension")), lift.day);
  }
  // Every movement is trained; a second exercise for the same movement may wait for the next block.
  const trained = new Set(state.lifts.flatMap((l) => l.items.map((i) => exercise(i.id).pattern)));
  assert.deepEqual(ids.map((id) => exercise(id).pattern).filter((p) => !trained.has(p)), []);
});

test("bodyweight exercises keep the repetitions someone already does", () => {
  const exercises = [{ id: "pushup", weight: 0, reps: 35 }, { id: "plank", weight: 0, reps: 45 }];
  const state = member({ exercises });
  train(state, TODAY, 14);
  assert.equal(s.lastResult(state, "pushup").reps, 35);
  assert.equal(s.lastResult(state, "plank").reps, 50);
});

test("the exercise library is complete and every exercise can be planned for half a year", () => {
  assert.equal(new Set(EXERCISES.map((x) => x.id)).size, EXERCISES.length);
  assert.equal(new Set(EXERCISES.map((x) => x.name)).size, EXERCISES.length);
  for (const x of EXERCISES) {
    const state = member({ minutes: 90, exercises: [{ id: x.id, weight: x.body ? 0 : 20, reps: 10 }] });
    train(state, TODAY, 182);
    assert.ok(s.lastResult(state, x.id), x.id);
    assert.deepEqual(cleanState(state).lifts, state.lifts, x.id);
  }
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
