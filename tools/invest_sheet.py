"""Tim's imaginary stock portfolio (sheet 'Invest'): one row of closing prices per 15th.

Tim has followed 13 stocks and an S&P 500 fund since 2025-04-15, each in the
listing he used (mixed currencies on purpose). The listings below were matched
against his own past prices (2026-12-05): median difference 0.0–1.4%.

Prices come from Yahoo Finance's public chart endpoint (no account, no key).
On a weekend or holiday the last close before the 15th is used.

Usage:
    python -m tools.invest_sheet prices 2026-11-15     # show, write nothing
    python -m tools.invest_sheet fill 2026-11-15
    python -m tools.invest_sheet fill-due [--today 2026-12-16]
    python -m tools.invest_sheet redate <row> 2026-09-15
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

from openpyxl import load_workbook

from tools import cashflow_xlsx as cx

WORKBOOK = Path("knowledge/private_cashflow.xlsx")
BACKUP_DIR = Path("knowledge/private_cashflow_backups")
SHEET = "Invest"
PRICE_TABLE, RETURN_TABLE, SP_TABLE = "Tabel1", "Tabel15", "Tabel5"
DAY = 15
JUMP_WARNING = 0.30

# Column in Tabel1 (or 'S&P' in Tabel5) -> Yahoo ticker, as matched to Tim's own prices.
LISTINGS: dict[str, str] = {
    "LVMH": "MC.PA",                  # EUR, Paris
    "Asml": "ASML.AS",                # EUR, Amsterdam
    "Tesla": "TSLA",                  # USD
    "Nvidia": "NVDA",                 # USD
    "Unilever": "UNA.AS",             # EUR, Amsterdam
    "Pepsico": "PEP",                 # USD
    "Tencent": "NNN1.F",              # EUR, Frankfurt
    "Novo nordisk": "NVO",            # USD (ADR)
    "Adobe": "ADB.DE",                # EUR, Xetra
    "Mercadolibre": "MELI",           # USD
    "Samsung electronics": "SMSD.IL", # USD, London (preferred-share GDR)
    "Palantir": "PLTR",               # USD
    "Quantum computing": "QUBT",      # USD
    "S&P": "VUSA.AS",                 # EUR, Vanguard S&P 500 UCITS ETF
}

Fetcher = Callable[[str, date, date], dict[date, float]]


class InvestError(Exception):
    pass


def yahoo_closes(ticker: str, start: date, end: date) -> dict[date, float]:
    """Daily closes between start and end (inclusive), keyed by the exchange's local date."""
    p1 = int(datetime(start.year, start.month, start.day, tzinfo=timezone.utc).timestamp())
    p2 = int(datetime(end.year, end.month, end.day, tzinfo=timezone.utc).timestamp()) + 86400
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?period1={p1}&period2={p2}&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    res = (data.get("chart", {}).get("result") or [None])[0]
    if not res or "timestamp" not in res:
        return {}
    offset = res.get("meta", {}).get("gmtoffset", 0)
    out: dict[date, float] = {}
    for ts, close in zip(res["timestamp"], res["indicators"]["quote"][0]["close"]):
        if close is not None:
            out[datetime.fromtimestamp(ts + offset, timezone.utc).date()] = float(close)
    return out


def prices_on(day: date, fetch: Fetcher = yahoo_closes) -> dict[str, float]:
    """Last close on or before `day` (at most a week back) for every listing."""
    out: dict[str, float] = {}
    missing = []
    for col, ticker in LISTINGS.items():
        closes = {d: c for d, c in fetch(ticker, day - timedelta(days=7), day).items() if d <= day}
        if not closes:
            missing.append(f"{col} ({ticker})")
            continue
        out[col] = round(closes[max(closes)], 3 if col == "S&P" else 2)
    if missing:
        raise InvestError("No price found for " + ", ".join(missing))
    return out


# --- workbook ----------------------------------------------------------------------

def _open(path: Path):
    with zipfile.ZipFile(path) as z:
        tables = cx._tables(z)
        sheet_path = cx._sheet_path(z, SHEET)
        names = z.namelist()
        text = {n for n in names if n.endswith(".xml") or n.endswith(".rels")}
        files = {n: cx._read(z, n) for n in text}
        binary = {n: z.read(n) for n in names if n not in text}
    for t in (PRICE_TABLE, RETURN_TABLE, SP_TABLE):
        if t not in tables:
            raise InvestError(f"Table {t} not found")
    return tables, sheet_path, names, files, binary


def price_rows(path: Path) -> list[tuple[int, date | None, bool]]:
    """(row, date, has prices) for every row of the price table."""
    tables = _open(path)[0]
    t = tables[PRICE_TABLE]
    ws = load_workbook(path)[SHEET]
    out = []
    for r in range(t.header_row + 1, t.last_row + 1):
        v = ws[f"{t.first_col}{r}"].value
        d = v.date() if isinstance(v, datetime) else None
        filled = any(isinstance(ws[f"{t.col_letter(c)}{r}"].value, (int, float)) for c in t.columns[1:])
        out.append((r, d, filled))
    return out


def next_15th(d: date) -> date:
    return date(d.year + d.month // 12, d.month % 12 + 1, DAY)


def due_dates(path: Path, today: date) -> list[date]:
    """Every 15th after the last filled row whose close is known (from the 16th on)."""
    rows = price_rows(path)
    last = max(d for _r, d, filled in rows if filled and d)
    out = []
    d = next_15th(last)
    while d < today:
        out.append(d)
        d = next_15th(d)
    return out


def redate(path: Path, row: int, new: date, backup_dir: Path = BACKUP_DIR) -> Path:
    tables, sheet_path, names, files, binary = _open(path)
    t = tables[PRICE_TABLE]
    if not t.header_row < row <= t.last_row:
        raise InvestError(f"Row {row} is not in the price table")
    files[sheet_path] = cx.set_cell(files[sheet_path], f"{t.first_col}{row}", value=cx.to_serial(new))
    return cx._save(path, names, files, binary, backup_dir)


def jumps(path: Path, day: date, prices: dict[str, float]) -> list[str]:
    """Moves of more than 30% against the previous filled row: worth a look, not an error."""
    rows = [(r, d) for r, d, filled in price_rows(path) if filled and d and d < day]
    if not rows:
        return []
    r, _ = max(rows, key=lambda x: x[1])
    tables = _open(path)[0]
    ws = load_workbook(path, data_only=True)[SHEET]
    out = []
    for col, new in prices.items():
        t = tables[SP_TABLE] if col == "S&P" else tables[PRICE_TABLE]
        old = ws[f"{t.col_letter(col)}{r}"].value
        if isinstance(old, (int, float)) and old and abs(new / old - 1) > JUMP_WARNING:
            out.append(f"{col}: {old} -> {new} ({(new / old - 1) * 100:+.0f}%)")
    return out


def fill(path: Path, day: date, prices: dict[str, float], backup_dir: Path = BACKUP_DIR) -> tuple[int, Path]:
    """Write one 15th: into its existing empty row, or a new row right after the last month."""
    if day.day != DAY:
        raise InvestError(f"Prices go on the {DAY}th, not {day}")
    rows = price_rows(path)
    tables, sheet_path, names, files, binary = _open(path)
    tp, tr, ts = tables[PRICE_TABLE], tables[RETURN_TABLE], tables[SP_TABLE]
    sheet = files[sheet_path]
    match = [(r, filled) for r, d, filled in rows if d == day]
    if match:
        row, filled = match[0]
        if filled:
            raise InvestError(f"{day} already has prices (row {row})")
    else:
        last = max(d for _r, d, _f in rows if d)
        if next_15th(last) != day:
            raise InvestError(f"Next row must be {next_15th(last)}, got {day}")
        row = tp.last_row + 1
        sheet = cx.set_cell(sheet, f"{tp.first_col}{row}", value=cx.to_serial(day),
                            style=cx._cell_style(sheet, f"{tp.first_col}{row - 1}"))
        files[tp.path] = cx._extend_table(files[tp.path], tp, row)
        cx._extend_charts(files, [tp, tr, ts], tp.last_row, row, sheet=SHEET)
    prev = row - 1

    def style(letter: str) -> str | None:
        return cx._cell_style(sheet, f"{letter}{prev}") or cx._cell_style(sheet, f"{letter}{row}")

    for col in tp.columns[1:]:
        letter = tp.col_letter(col)
        sheet = cx.set_cell(sheet, f"{letter}{row}", value=prices[col], style=style(letter))
    # Return table: same date, and the row above's formulas (they all compare with the first row).
    for t in (tr, ts):
        if t.last_row < row:
            if t.last_row != row - 1:
                raise InvestError(f"{t.name} ends at row {t.last_row}; cannot reach row {row}")
            files[t.path] = cx._extend_table(files[t.path], t, row)
    sheet = cx.set_cell(sheet, f"{tr.first_col}{row}", value=cx.to_serial(day), style=style(tr.first_col))
    for t, cols in ((tr, tr.columns[1:]), (ts, ts.columns[1:])):
        for col in cols:
            letter = t.col_letter(col)
            f = cx._cell_formula(sheet, f"{letter}{prev}")
            if f:
                sheet = cx.set_cell(sheet, f"{letter}{row}", formula=f, style=style(letter))
    sp = ts.col_letter("S&P")
    sheet = cx.set_cell(sheet, f"{sp}{row}", value=prices["S&P"], style=style(sp))
    files[sheet_path] = cx.recalc(sheet, tables)
    return row, cx._save(path, names, files, binary, backup_dir)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="tools.invest_sheet")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("prices", "fill"):
        sub.add_parser(name).add_argument("day", type=date.fromisoformat)
    fd = sub.add_parser("fill-due")
    fd.add_argument("--today", type=date.fromisoformat, default=date.today())
    rd = sub.add_parser("redate")
    rd.add_argument("row", type=int)
    rd.add_argument("day", type=date.fromisoformat)
    a = p.parse_args(argv)
    try:
        if a.cmd == "prices":
            for col, v in prices_on(a.day).items():
                print(f"{col}: {v}")
        elif a.cmd == "redate":
            b = redate(WORKBOOK, a.row, a.day)
            print(f"Backup: {b}\nRow {a.row} now dated {a.day}")
        else:
            days = [a.day] if a.cmd == "fill" else due_dates(WORKBOOK, a.today)
            if not days:
                print("Nothing due.")
            for d in days:
                prices = prices_on(d)
                warn = jumps(WORKBOOK, d, prices)
                row, b = fill(WORKBOOK, d, prices)
                print(f"Filled {d} in row {row} (backup {b.name}): " +
                      ", ".join(f"{k} {v}" for k, v in prices.items()))
                for w in warn:
                    print(f"CHECK: {w}")
    except (InvestError, cx.WorkbookError, OSError) as e:
        print(f"REFUSED: {e}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
