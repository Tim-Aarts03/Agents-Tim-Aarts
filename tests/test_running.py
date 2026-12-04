import re
from datetime import date, timedelta
from pathlib import Path

import pytest

from tools.running import (
    GROWTH,
    INTERVALS,
    MARATHON_GROWTH,
    TAPER,
    TEMPO_BLOCKS,
    GoalRace,
    LogRow,
    Race,
    Run,
    RunningConfig,
    all_runs,
    easy_run_km,
    easy_share,
    easy_week_due,
    feel_trend,
    format_duration,
    hr_zones,
    longest_recent_km,
    parse_duration,
    parse_strava_date,
    predict_race_time,
    quality_options,
    race_phase,
    read_log,
    read_strava_runs,
    return_phase,
    status,
    training_paces,
    upsert_log,
    vdot,
    warnings,
    week_target,
    weekly_km,
)

FRIDAY = date(2026, 12, 4)


def cfg() -> RunningConfig:
    return RunningConfig(
        race=Race(distance_m=5000, time="21:23", date=date(2026, 6, 19)),
        max_hr=197,
        zone_pct=[50, 60, 70, 80, 90, 100],
        run_days={"monday": "long", "wednesday": "quality", "friday": "easy", "sunday": "easy"},
        gym_days={"tuesday": "failure", "thursday": "rir2", "saturday": "failure"},
        easy_km=7.0,
    )


def run(day: date, km: float, pace_s: float = 360, hr: float | None = 140) -> Run:
    return Run(day=day, km=km, time_s=km * pace_s, avg_hr=hr, source="strava")


def test_duration_round_trip():
    assert parse_duration("21:23") == 1283
    assert parse_duration("1:02:03") == 3723
    assert format_duration(3723) == "1:02:03"
    assert format_duration(1283) == "21:23"


def test_vdot_matches_daniels_table():
    # Daniels' table: VDOT 50 ≈ 5 km in 19:57.
    assert vdot(5000, parse_duration("19:57")) == pytest.approx(50, abs=0.3)
    v = vdot(5000, 1283)
    assert predict_race_time(v, 5000) == pytest.approx(1283, abs=1)


def test_training_paces_order_and_known_values():
    sec = training_paces(cfg().race)["sec_per_km"]
    assert sec["easy_slow"] > sec["easy_fast"] > sec["marathon"] > sec["threshold"] > sec["interval"] > sec["repetition"]
    # VDOT ≈ 46: Daniels gives T ≈ 4:33/km and I ≈ 4:12/km.
    assert sec["threshold"] == pytest.approx(273, abs=4)
    assert sec["interval"] == pytest.approx(252, abs=4)


def test_hr_zones_match_garmin_screen():
    assert hr_zones(197, [50, 60, 70, 80, 90, 100]) == {
        "z1": "99-117", "z2": "118-137", "z3": "138-157", "z4": "158-176", "z5": "177-197",
    }


def test_spike_limit_uses_longest_run_of_last_30_days():
    runs = [run(FRIDAY - timedelta(days=40), 20), run(FRIDAY - timedelta(days=4), 12), run(FRIDAY - timedelta(days=2), 10)]
    runs += [run(FRIDAY - timedelta(days=d), 5) for d in (32, 24, 16, 8)]  # no break in between
    assert longest_recent_km(runs, FRIDAY) == 12
    assert status(cfg(), runs, [], FRIDAY)["max_single_run_km"] == 13.2


def test_weekly_km_only_complete_weeks():
    monday = date(2026, 11, 30)
    runs = [run(monday - timedelta(days=7), 10), run(monday - timedelta(days=5), 5), run(monday, 12)]
    weeks = weekly_km(runs, FRIDAY, weeks=2)
    assert weeks == [{"week_of": "2026-11-16", "km": 0.0}, {"week_of": "2026-11-23", "km": 15.0}]


def test_easy_week_due_after_three_build_weeks():
    assert easy_week_due([{"km": 20}, {"km": 24}, {"km": 26}, {"km": 28}])
    assert not easy_week_due([{"km": 28}, {"km": 18}, {"km": 24}, {"km": 26}])


def test_easy_share_counts_time_in_zone_1_2():
    runs = [run(FRIDAY - timedelta(days=1), 10, hr=130), run(FRIDAY - timedelta(days=2), 10, hr=160)]
    assert easy_share(runs, FRIDAY, 137) == 0.5
    assert easy_share([], FRIDAY, 137) is None


def test_status_session_and_gym_context():
    s = status(cfg(), [], [], date(2026, 12, 2))  # Wednesday
    assert s["session_type"] == "quality"
    assert s["gym_yesterday"] == "failure"
    assert status(cfg(), [], [], date(2026, 12, 1))["session_type"] == "rest"


def test_low_feel_twice_triggers_warning():
    log = [LogRow(date=FRIDAY - timedelta(days=4), feel=2), LogRow(date=FRIDAY - timedelta(days=2), feel=1)]
    assert any("feel" in w for w in warnings([], log, FRIDAY))


def test_log_upsert_plan_then_actual(tmp_path: Path):
    path = tmp_path / "running.csv"
    upsert_log(FRIDAY, {"session_type": "easy", "planned_km": 7.0, "planned_summary": "7 km easy"}, path)
    row = upsert_log(FRIDAY, {"actual_km": 7.2, "actual_time_s": 2600.0, "avg_hr": 135.0, "feel": 4}, path)
    assert row.planned_km == 7.0 and row.actual_km == 7.2
    assert len(read_log(path)) == 1


def test_logged_actual_overrides_strava_same_day():
    strava = [run(FRIDAY, 7.0)]
    log = [LogRow(date=FRIDAY, actual_km=7.3, actual_time_s=2600.0, feel=4)]
    merged = all_runs(strava, log)
    assert len(merged) == 1 and merged[0].km == 7.3 and merged[0].source == "log"


def test_parse_strava_dates_dutch_and_english():
    assert parse_strava_date("2 dec 2026, 11:26:06") == date(2026, 12, 2)
    assert parse_strava_date("19 mrt 2026, 16:14:48") == date(2026, 3, 19)
    assert parse_strava_date("Mar 19, 2026, 4:14:48 PM") == date(2026, 3, 19)


def test_read_strava_runs_uses_last_distance_column(tmp_path: Path):
    csv_text = (
        "Datum van activiteit,Activiteitstype,Afstand,Beweegtijd,Afstand,Gemiddelde hartslag\n"
        '"2 dec 2026, 11:26:06",Hardloopsessie,"10,82",3367.0,10821.0,165.0\n'
        '"1 dec 2026, 10:00:00",Zwemmen,"1,00",1800.0,1000.0,\n'
    )
    path = tmp_path / "activities.csv"
    path.write_text(csv_text, encoding="utf-8")
    runs = read_strava_runs(path)
    assert len(runs) == 1
    assert runs[0].km == pytest.approx(10.821)
    assert runs[0].avg_hr == 165.0


def test_break_longer_than_30_days_still_has_a_limit():
    runs = [run(FRIDAY - timedelta(days=35 + 2 * i), 12) for i in range(8)]
    result = status(cfg(), runs, [], FRIDAY)
    assert result["max_single_run_km"] == 6.0
    assert result["return_after_break"]["walk_breaks"] is True


def test_rebuild_lasts_as_long_as_the_break():
    runs = [run(FRIDAY - timedelta(days=22), 10), run(FRIDAY - timedelta(days=1), 5)]
    assert return_phase(runs, FRIDAY)["factor"] == 0.5
    later = [*runs, *(run(FRIDAY + timedelta(days=d), 5) for d in (5, 11, 17))]
    assert return_phase(later, FRIDAY + timedelta(days=12))["factor"] == 0.75
    assert return_phase(later, FRIDAY + timedelta(days=21)) is None


def test_hard_sessions_have_long_enough_repetitions():
    for target in (15, 30, 45, 60):
        o = quality_options(target, training_paces(cfg().race)["sec_per_km"])
        assert o["interval"]["minutes"] >= 2 and o["interval"]["reps"] * o["interval"]["minutes"] >= 12
        assert o["threshold"]["reps"] * o["threshold"]["minutes"] >= 10


def test_feel_steers_the_week_both_ways():
    def log(*feels: int) -> list[LogRow]:
        return [LogRow(date=FRIDAY - timedelta(days=9 - 2 * i), feel=f) for i, f in enumerate(feels)]

    runs = [run(FRIDAY - timedelta(days=d), 8) for d in range(1, 35, 2)]
    trends = [feel_trend(log(*f), FRIDAY) for f in ((2, 2), (4, 4, 2), (3, 4, 4), (4, 4, 5))]
    assert trends == ["tired", "heavy", "normal", "good"]
    targets = [week_target(runs, FRIDAY, t, False, None) for t in trends]
    assert targets == sorted(targets) and len(set(targets)) == 4


def test_marathon_taper_takes_three_weeks_then_recovery():
    goal = GoalRace(distance_km=42.195, date=FRIDAY)
    phases = [race_phase(goal, FRIDAY - timedelta(days=d)) for d in (22, 21, 14, 7, 0, -5)]
    assert phases[0] is None
    assert [p["factor"] for p in phases[1:]] == [0.8, 0.6, 0.45, 0.0, 0.5]


def test_marathon_build_up_uses_the_full_safe_step():
    runs = [run(FRIDAY - timedelta(days=d), 12 if d % 7 == 4 else 8) for d in range(1, 35, 2)]
    config = cfg()
    config.goal_race = GoalRace(distance_km=42.195, date=FRIDAY + timedelta(weeks=15))
    log = [LogRow(date=FRIDAY - timedelta(days=2), feel=3)]
    s = status(config, runs, log, FRIDAY)
    assert s["long_run_km"] <= s["max_single_run_km"] == 13.2
    if not s["easy_week_due"]:
        assert s["long_run_km"] == 13.2


def test_same_rules_as_the_website():
    js = (Path(__file__).parent.parent / "coach_site" / "engine.js").read_text(encoding="utf-8")

    def numbers(start: str) -> list[float]:
        line = next(x for x in js.splitlines() if x.startswith(start))
        return [float(n) for n in re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?!\w)", line.split("=", 1)[1])]

    assert numbers("const INTERVALS") == [n for o in INTERVALS for n in o]
    assert numbers("const TEMPO_BLOCKS") == [n for o in TEMPO_BLOCKS for n in o]
    assert numbers("const TAPER") == TAPER["short"] + TAPER["marathon"]
    assert numbers("const GROWTH") == [*GROWTH, *GROWTH, *MARATHON_GROWTH]


def test_easy_runs_fill_what_is_left_of_the_week():
    assert easy_run_km(cfg(), 32.0, 21.0, FRIDAY, 13.0) == 5.5  # Friday and Sunday left
    assert easy_run_km(cfg(), 32.0, 0.0, FRIDAY, 13.0) == 7.0  # missed runs are not made up
    assert easy_run_km(cfg(), 32.0, 40.0, FRIDAY, 13.0) == 4.0
