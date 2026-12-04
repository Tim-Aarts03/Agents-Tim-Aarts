"""Running coach: training paces, heart-rate zones, load checks and the run log.

The `running-session-planner` agent writes the session text; this module does
all arithmetic: paces from a race result (Daniels' VDOT formulas), HR zones,
the longest-run spike check, weekly volume and the plan-vs-actual log.

Principles behind the numbers: `knowledge/running_principles.md`.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

from pydantic import BaseModel, Field

CONFIG_PATH = Path("knowledge/private_running.json")
LOG_PATH = Path("logs/running.csv")
MARATHON_M = 42195.0
SPIKE_LIMIT = 1.10  # single run > 110% of longest run in 30 days raises injury risk
SPIKE_WINDOW_DAYS = 30
BUILD_WEEKS_BEFORE_EASY = 3  # coaching rule: an easier week after three build weeks
EASY_WEEK_FACTOR = 0.75
# The rules below mirror coach_site/engine.js; change both together.
GROWTH = (1.07, 1.10)  # weekly growth: normal, after good runs
MARATHON_GROWTH = (1.10, 1.15)
VOLUME_CEILING_KM = 40.0  # no further growth without a marathon date (own choice)
MARATHON_CEILING_KM = 65.0
TAPER = {"short": [0.5], "marathon": [0.45, 0.6, 0.8]}  # share of normal distance, last week first
MAX_LONG_MINUTES = 180
# Repetitions, minutes hard, minutes jogging between.
INTERVALS = [(5, 4, 3.0), (4, 4, 3.0), (5, 3, 2.0), (6, 2, 1.5)]
TEMPO_BLOCKS = [(3, 10, 2.0), (3, 8, 2.0), (2, 8, 2.0), (2, 5, 2.0)]
BREAK_DAYS = 10  # from this many days off, training restarts at half distance
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
DUTCH_MONTHS = {
    "jan": 1, "feb": 2, "mrt": 3, "mar": 3, "apr": 4, "mei": 5, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "okt": 10, "oct": 10, "nov": 11, "dec": 12,
}
LOG_FIELDS = [
    "date", "session_type", "planned_km", "planned_summary",
    "actual_km", "actual_time_s", "avg_hr", "feel", "notes",
]


class Race(BaseModel):
    distance_m: float = Field(gt=0)
    time: str
    date: date


class GoalRace(BaseModel):
    distance_km: float = Field(gt=0)
    date: date


class RunningConfig(BaseModel):
    race: Race
    max_hr: int = Field(gt=100, lt=240)
    zone_pct: list[int] = Field(min_length=6, max_length=6)
    run_days: dict[str, str]
    gym_days: dict[str, str]
    easy_km: float = Field(gt=0)
    strava_export: str | None = None
    goal_race: GoalRace | None = None


class Run(BaseModel):
    day: date
    km: float
    time_s: float
    avg_hr: float | None = None
    feel: int | None = None
    source: str


class LogRow(BaseModel):
    date: date
    session_type: str = ""
    planned_km: float | None = None
    planned_summary: str = ""
    actual_km: float | None = None
    actual_time_s: float | None = None
    avg_hr: float | None = None
    feel: int | None = Field(default=None, ge=1, le=5)
    notes: str = ""


# ---------- time and pace helpers ----------

def parse_duration(text: str) -> float:
    """'21:23' -> 1283 s, '1:02:03' -> 3723 s."""
    parts = [float(p) for p in text.strip().split(":")]
    seconds = 0.0
    for p in parts:
        seconds = seconds * 60 + p
    return seconds


def format_duration(seconds: float) -> str:
    seconds = int(round(seconds))
    h, rest = divmod(seconds, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def format_pace(sec_per_km: float) -> str:
    return format_duration(sec_per_km) + "/km"


# ---------- Daniels / Gilbert VDOT ----------

def _vo2_at_speed(v_m_per_min: float) -> float:
    return -4.60 + 0.182258 * v_m_per_min + 0.000104 * v_m_per_min**2


def _fraction_sustainable(t_min: float) -> float:
    return 0.8 + 0.1894393 * math.exp(-0.012778 * t_min) + 0.2989558 * math.exp(-0.1932605 * t_min)


def vdot(distance_m: float, time_s: float) -> float:
    t_min = time_s / 60
    return _vo2_at_speed(distance_m / t_min) / _fraction_sustainable(t_min)


def _speed_for_vo2(vo2: float) -> float:
    """Inverse of _vo2_at_speed (m/min)."""
    a, b, c = 0.000104, 0.182258, -4.60 - vo2
    return (-b + math.sqrt(b * b - 4 * a * c)) / (2 * a)


def pace_at_fraction(vdot_value: float, fraction: float) -> float:
    """Seconds per km when running at `fraction` of VDOT."""
    return 60_000 / _speed_for_vo2(vdot_value * fraction)


def predict_race_time(vdot_value: float, distance_m: float) -> float:
    """Race time (s) with the same VDOT, solved by bisection."""
    lo, hi = 60.0, 12 * 3600.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if vdot(distance_m, mid) > vdot_value:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def training_paces(race: Race) -> dict:
    v = vdot(race.distance_m, parse_duration(race.time))
    interval = pace_at_fraction(v, 0.975)
    paces = {
        "easy_slow": pace_at_fraction(v, 0.62),
        "easy_fast": pace_at_fraction(v, 0.70),
        "marathon": predict_race_time(v, MARATHON_M) / (MARATHON_M / 1000),
        "threshold": pace_at_fraction(v, 0.88),
        "interval": interval,
        "repetition": interval - 15,  # Daniels: R ≈ I minus 6 s per 400 m
    }
    return {
        "vdot": round(v, 1),
        "based_on": f"{race.distance_m / 1000:g} km in {race.time} on {race.date}",
        "sec_per_km": {k: round(s) for k, s in paces.items()},
        "pace": {k: format_pace(s) for k, s in paces.items()},
        "predicted": {
            "10k": format_duration(predict_race_time(v, 10_000)),
            "marathon": format_duration(predict_race_time(v, MARATHON_M)),
        },
    }


def _half_up(x: float) -> int:
    # Garmin shows 98.5 as 99; Python's round() would give 98.
    return math.floor(x + 0.5)


def hr_zones(max_hr: int, zone_pct: list[int]) -> dict[str, str]:
    bounds = [_half_up(max_hr * p / 100) for p in zone_pct]
    zones = {}
    for i in range(5):
        upper = bounds[i + 1] - 1 if i < 4 else bounds[i + 1]
        zones[f"z{i + 1}"] = f"{bounds[i]}-{upper}"
    return zones


def zone_upper(max_hr: int, zone_pct: list[int], zone: int) -> int:
    return _half_up(max_hr * zone_pct[zone] / 100) - 1


# ---------- data sources ----------

def load_config(path: Path = CONFIG_PATH) -> RunningConfig:
    return RunningConfig.model_validate_json(path.read_text(encoding="utf-8"))


def _num(text: str | None) -> float | None:
    if text is None or text.strip() == "":
        return None
    return float(text.replace(",", "."))


def parse_strava_date(text: str) -> date:
    """'2 dec 2026, 11:26:06' (Dutch export) or 'Dec 2, 2026, ...' (English)."""
    head = text.replace(",", " ").split()
    if head[0].isdigit():
        d, mon, y = head[0], head[1], head[2]
    else:
        mon, d, y = head[0], head[1], head[2]
    return date(int(y), DUTCH_MONTHS[mon[:3].lower()], int(d))


def read_strava_runs(path: Path) -> list[Run]:
    """Runs from a Strava bulk export. Duplicate headers: the last one (metres) wins."""
    if not path.exists():
        return []
    runs = []
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("Activiteitstype", row.get("Activity Type")) not in ("Hardloopsessie", "Run"):
                continue
            metres = _num(row.get("Afstand", row.get("Distance")))
            moving = _num(row.get("Beweegtijd", row.get("Moving Time")))
            if not metres or not moving:
                continue
            runs.append(Run(
                day=parse_strava_date(row.get("Datum van activiteit", row.get("Activity Date", ""))),
                km=metres / 1000,
                time_s=moving,
                avg_hr=_num(row.get("Gemiddelde hartslag", row.get("Average Heart Rate"))),
                source="strava",
            ))
    return runs


def read_log(path: Path = LOG_PATH) -> list[LogRow]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return [
            LogRow.model_validate({k: (v if v != "" else None) for k, v in row.items()
                                   if k in LOG_FIELDS} | {
                "session_type": row.get("session_type") or "",
                "planned_summary": row.get("planned_summary") or "",
                "notes": row.get("notes") or "",
            })
            for row in csv.DictReader(f)
        ]


def write_log(rows: list[LogRow], path: Path = LOG_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = sorted(rows, key=lambda r: r.date)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        w.writeheader()
        for r in rows:
            data = r.model_dump()
            w.writerow({k: ("" if data[k] is None else data[k]) for k in LOG_FIELDS})


def upsert_log(row_date: date, updates: dict, path: Path = LOG_PATH) -> LogRow:
    rows = read_log(path)
    existing = next((r for r in rows if r.date == row_date), None)
    if existing is None:
        existing = LogRow(date=row_date)
        rows.append(existing)
    merged = LogRow.model_validate(existing.model_dump() | {k: v for k, v in updates.items() if v is not None})
    rows = [merged if r.date == row_date else r for r in rows]
    write_log(rows, path)
    return merged


def all_runs(strava: list[Run], log: list[LogRow]) -> list[Run]:
    """Strava history plus logged actuals; Tim's own log line wins on the same day."""
    logged = {
        r.date: Run(day=r.date, km=r.actual_km, time_s=r.actual_time_s or 0.0,
                    avg_hr=r.avg_hr, feel=r.feel, source="log")
        for r in log if r.actual_km
    }
    merged = [r for r in strava if r.day not in logged] + list(logged.values())
    return sorted(merged, key=lambda r: r.day)


# ---------- load checks ----------

def longest_recent_km(runs: list[Run], today: date, window: int = SPIKE_WINDOW_DAYS) -> float:
    start = today - timedelta(days=window)
    recent = [r.km for r in runs if start <= r.day < today]
    return max(recent, default=0.0)


def return_phase(runs: list[Run], today: date) -> dict | None:
    """Rebuild after the latest break: half distance first, then 75%, for as long as the break lasted."""
    days = sorted({r.day for r in runs if r.day < today})
    if not days:
        return None
    gaps = [(a, b) for a, b in zip(days, days[1:]) if (b - a).days >= BREAK_DAYS]
    if (today - days[-1]).days >= BREAK_DAYS:
        before, restart = days[-1], today
    elif gaps:
        before, restart = gaps[-1]
    else:
        return None
    length, since = (restart - before).days, (today - restart).days
    if since >= length:
        return None
    factor = 0.5 if since < length / 2 else 0.75
    return {
        "days_off": length,
        "factor": factor,
        "max_km": round(longest_recent_km(runs, before + timedelta(days=1)) * factor, 1),
        "walk_breaks": length >= 28 and since < 14,
    }


def weekly_km(runs: list[Run], today: date, weeks: int = 4) -> list[dict]:
    """Complete ISO weeks before the current one, oldest first."""
    this_monday = today - timedelta(days=today.weekday())
    totals: dict[date, float] = defaultdict(float)
    for r in runs:
        monday = r.day - timedelta(days=r.day.weekday())
        totals[monday] += r.km
    out = []
    for i in range(weeks, 0, -1):
        monday = this_monday - timedelta(weeks=i)
        out.append({"week_of": monday.isoformat(), "km": round(totals.get(monday, 0.0), 1)})
    return out


def easy_week_due(weeks: list[dict]) -> bool:
    """True after BUILD_WEEKS_BEFORE_EASY weeks without a clearly lower week."""
    kms = [w["km"] for w in weeks]
    if len(kms) < BUILD_WEEKS_BEFORE_EASY + 1:
        return False
    tail = kms[-(BUILD_WEEKS_BEFORE_EASY + 1):]
    return all(b >= a * 0.9 for a, b in zip(tail, tail[1:])) and all(k > 0 for k in tail)


def easy_share(runs: list[Run], today: date, easy_hr_max: int, days: int = 28) -> float | None:
    """Share of run time with avg HR in zone 1–2 (run-level approximation)."""
    start = today - timedelta(days=days)
    recent = [r for r in runs if start <= r.day < today and r.avg_hr]
    total = sum(r.time_s for r in recent)
    if not total:
        return None
    return round(sum(r.time_s for r in recent if r.avg_hr <= easy_hr_max) / total, 2)


def warnings(runs: list[Run], log: list[LogRow], today: date) -> list[str]:
    out = []
    feels = [r.feel for r in sorted(log, key=lambda r: r.date) if r.feel and r.date < today]
    if len(feels) >= 2 and feels[-1] <= 2 and feels[-2] <= 2:
        out.append("feel <= 2 twice in a row: plan easier")
    yesterday_gap = [r for r in runs if r.day < today]
    if yesterday_gap and (today - yesterday_gap[-1].day).days > 10:
        out.append(f"no run for {(today - yesterday_gap[-1].day).days} days: restart gently")
    return out


def feel_trend(log: list[LogRow], today: date) -> str:
    """'tired' (last two heavy), 'heavy' (last one, hard sessions aside), 'good' (last three), else 'normal'."""
    rated = [r for r in sorted(log, key=lambda r: r.date) if r.feel and r.date < today]
    feels = [r.feel for r in rated]
    if len(feels) >= 2 and max(feels[-2:]) <= 2:
        return "tired"
    if feels and feels[-1] <= 2 and rated[-1].session_type != "quality":
        return "heavy"
    return "good" if len(feels) >= 3 and min(feels[-3:]) >= 4 else "normal"


def race_phase(goal: GoalRace | None, today: date) -> dict | None:
    """Taper before and recovery after the goal race; None outside those weeks."""
    if not goal:
        return None
    marathon = goal.distance_km >= 40
    steps = TAPER["marathon" if marathon else "short"]
    left = (goal.date - today).days
    start = goal.date - timedelta(weeks=len(steps))
    if left == 0:
        return {"phase": "race day", "factor": 0.0, "start": start}
    if 0 < left <= 7 * len(steps):
        return {"phase": "taper", "factor": steps[math.ceil(left / 7) - 1], "start": start}
    if marathon and -14 <= left < 0:
        return {"phase": "recovery", "factor": 0.5, "start": start}
    return None


def week_target(runs: list[Run], today: date, trend: str, easy_week: bool, goal: GoalRace | None) -> float:
    """Distance for this week, from the two fullest of the last four complete weeks."""
    phase = race_phase(goal, today)
    weeks = weekly_km(runs, phase["start"] if phase else today)
    base = sum(sorted((w["km"] for w in weeks), reverse=True)[:2]) / 2
    marathon = bool(goal and goal.distance_km >= 40 and goal.date > today)
    if phase:
        factor = phase["factor"]
    elif easy_week:
        factor = EASY_WEEK_FACTOR
    elif trend == "tired":
        factor = 0.85
    elif trend == "heavy" or base >= (MARATHON_CEILING_KM if marathon else VOLUME_CEILING_KM):
        factor = 1.0
    else:
        factor = (MARATHON_GROWTH if marathon else GROWTH)[trend == "good"]
    return round(base * factor, 1)


def long_run_km(target: float, longest: float, easy_sec: float, limit: float | None, building_marathon: bool) -> float:
    """Long run for this week: 40% of the week, or a full 10% step while building to a marathon."""
    km = min(longest * SPIKE_LIMIT, target * 0.5, 32.0) if building_marathon else target * 0.4
    km = min(km, MAX_LONG_MINUTES * 60 / easy_sec, limit if limit is not None else km)
    return math.floor(km * 10 + 1e-9) / 10


def easy_run_km(cfg: RunningConfig, target: float, done: float, today: date, limit: float | None) -> float:
    """What is left of the week, spread over the remaining run days."""
    days_left = sum(day in cfg.run_days for day in WEEKDAYS[today.weekday():])
    km = min((target - done) / max(days_left, 1), max(cfg.easy_km, target * 0.22))
    km = max(km, 4.0)
    return math.floor(min(km, limit if limit is not None else km) * 2 + 1e-9) / 2


def quality_options(target: float, paces: dict[str, int]) -> dict[str, dict]:
    """Hard part of the interval, threshold and short (little time) session, with a spec for `total`."""
    def build(option: tuple[int, int, float], pace: str) -> dict:
        reps, minutes, rest = option
        work, jog = minutes * 60 / paces[pace], rest * 60 / paces["easy_slow"]
        return {"reps": reps, "minutes": minutes, "rest_minutes": rest, "pace": format_pace(paces[pace]),
                "km_per_rep": round(work, 2), "total_spec": f"{reps}x{work:.2f}:{pace},{reps - 1}x{jog:.2f}:jog"}

    def fitting(options: list[tuple[int, int, float]], pace: str) -> tuple[int, int, float]:
        budget = target * 0.12 * paces[pace] / 60
        return next((o for o in options if o[0] * o[1] <= budget), options[-1])

    return {
        "interval": build(fitting(INTERVALS, "interval"), "interval"),
        "threshold": build(fitting(TEMPO_BLOCKS, "threshold"), "threshold"),
        "short_interval": build((5, 2, 1.0), "interval"),
        "short_threshold": build((2, 5, 1.0), "threshold"),
    }


def status(cfg: RunningConfig, runs: list[Run], log: list[LogRow], today: date) -> dict:
    weekday = WEEKDAYS[today.weekday()]
    yesterday = WEEKDAYS[(today.weekday() - 1) % 7]
    longest = longest_recent_km(runs, today)
    weeks = weekly_km(runs, today)
    week_start = today - timedelta(days=today.weekday())
    this_week = round(sum(r.km for r in runs if week_start <= r.day < today), 1)
    last_runs = [
        {"date": r.day.isoformat(), "km": round(r.km, 1),
         "pace": format_pace(r.time_s / r.km) if r.km and r.time_s else None,
         "avg_hr": r.avg_hr, "feel": r.feel, "source": r.source}
        for r in [r for r in runs if r.day < today][-6:]
    ]
    plan_vs_actual = [r.model_dump(mode="json") for r in sorted(log, key=lambda r: r.date) if r.date < today][-4:]
    easy_max = zone_upper(cfg.max_hr, cfg.zone_pct, 2)
    back = return_phase(runs, today)
    limits = [longest * SPIKE_LIMIT] if longest else []
    if back:
        limits.append(back["max_km"])
    limit = round(min(limits), 1) if limits else None
    trend = feel_trend(log, today)
    easy_week = easy_week_due(weeks)
    phase = race_phase(cfg.goal_race, today)
    target = week_target(runs, today, trend, easy_week, cfg.goal_race)
    paces = training_paces(cfg.race)
    marathon = bool(cfg.goal_race and cfg.goal_race.distance_km >= 40 and cfg.goal_race.date > today)
    building = marathon and not (phase or back or easy_week or trend == "tired")
    return {
        "date": today.isoformat(),
        "weekday": weekday,
        "session_type": cfg.run_days.get(weekday, "rest"),
        "gym_yesterday": cfg.gym_days.get(yesterday),
        "gym_today": cfg.gym_days.get(weekday),
        "gym_tomorrow": cfg.gym_days.get(WEEKDAYS[(today.weekday() + 1) % 7]),
        "longest_run_30d_km": round(longest, 1),
        "max_single_run_km": limit,
        "feel_trend": trend,
        "race_phase": {k: phase[k] for k in ("phase", "factor")} if phase else None,
        "week_target_km": None if back else target,
        "long_run_km": None if back else long_run_km(target, longest, paces["sec_per_km"]["easy_slow"], limit, building),
        "easy_run_km": None if back else easy_run_km(cfg, target, this_week, today, limit),
        "quality_options": None if back else quality_options(target, paces["sec_per_km"]),
        "return_after_break": back,
        "km_this_week_so_far": this_week,
        "last_weeks": weeks,
        "easy_week_due": easy_week,
        "easy_share_28d": easy_share(runs, today, easy_max),
        "easy_hr_max": easy_max,
        "hr_zones": hr_zones(cfg.max_hr, cfg.zone_pct),
        "paces": paces["pace"],
        "last_runs": last_runs,
        "plan_vs_actual": plan_vs_actual,
        "warnings": warnings(runs, log, today),
    }


def segments_total(spec: str) -> dict:
    """'2:easy_fast,5x1:interval,5x0.4:jog' -> total km and duration.

    Each part is `<km>:<pace-name or m:ss>`, optionally `<n>x<km>`; `15min:<pace>` gives a duration.
    """
    cfg = load_config()
    paces = training_paces(cfg.race)["sec_per_km"]
    paces["jog"] = paces["easy_slow"]
    total_km = total_s = 0.0
    for part in spec.split(","):
        dist, pace = part.strip().split(":", 1)
        reps, _, km = dist.partition("x") if "x" in dist else ("1", "", dist)
        sec = paces[pace] if pace in paces else parse_duration(pace)
        one = float(km[:-3]) * 60 / sec if km.endswith("min") else float(km)
        km_total = int(reps) * one
        total_km += km_total
        total_s += km_total * sec
    return {"km": round(total_km, 2), "duration": format_duration(total_s)}


# ---------- CLI ----------

def _date(text: str | None) -> date:
    return date.fromisoformat(text) if text else date.today()


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="tools.running")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("paces")
    sub.add_parser("zones")
    s = sub.add_parser("status")
    s.add_argument("--date")
    t = sub.add_parser("total", help="sum segments: '2:easy_fast,5x1:interval'")
    t.add_argument("spec")
    pl = sub.add_parser("plan")
    pl.add_argument("--date")
    pl.add_argument("--type", required=True)
    pl.add_argument("--km", type=float, required=True)
    pl.add_argument("--summary", required=True)
    a = sub.add_parser("actual")
    a.add_argument("--date")
    a.add_argument("--km", type=float, required=True)
    a.add_argument("--time", required=True, help="mm:ss or h:mm:ss")
    a.add_argument("--hr", type=float)
    a.add_argument("--feel", type=int, choices=range(1, 6))
    a.add_argument("--notes", default="")
    args = p.parse_args(argv)

    cfg = load_config()
    if args.cmd == "paces":
        out = training_paces(cfg.race)
    elif args.cmd == "zones":
        out = {"max_hr": cfg.max_hr, "zones": hr_zones(cfg.max_hr, cfg.zone_pct)}
    elif args.cmd == "status":
        strava = read_strava_runs(Path(cfg.strava_export)) if cfg.strava_export else []
        log = read_log()
        out = status(cfg, all_runs(strava, log), log, _date(args.date))
    elif args.cmd == "total":
        out = segments_total(args.spec)
    elif args.cmd == "plan":
        out = upsert_log(_date(args.date), {"session_type": args.type, "planned_km": args.km,
                                            "planned_summary": args.summary}).model_dump(mode="json")
    else:
        out = upsert_log(_date(args.date), {"actual_km": args.km, "actual_time_s": parse_duration(args.time),
                                            "avg_hr": args.hr, "feel": args.feel,
                                            "notes": args.notes or None}).model_dump(mode="json")
    json.dump(out, sys.stdout, indent=2, ensure_ascii=False)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
