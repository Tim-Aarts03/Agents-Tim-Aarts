import zipfile
from datetime import date, datetime
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.worksheet.table import Table

from tools import invest_sheet as inv


def make_workbook(path: Path, empty_last: bool = True) -> None:
    """Mini version of Tim's Invest sheet: prices C:E, returns G:J, S&P L:M."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Invest"
    for c, h in zip("CDE", ["Datum", "LVMH", "Tesla"]):
        ws[f"{c}2"] = h
    for c, h in zip("GHIJ", ["Datum", "LVMH", "Tesla", "gemiddeld"]):
        ws[f"{c}2"] = h
    ws["L2"], ws["M2"] = "S&P", "Gemiddeld"
    data = [(date(2026, 8, 15), 100, 200, 50.0), (date(2026, 9, 15), 110, 180, 55.0)]
    for i, (d, lv, ts, sp) in enumerate(data):
        r = 3 + i
        ws[f"C{r}"], ws[f"D{r}"], ws[f"E{r}"] = datetime(d.year, d.month, d.day), lv, ts
        ws[f"G{r}"] = datetime(d.year, d.month, d.day)
        ws[f"H{r}"] = "=Tabel1[[#This Row],[LVMH]]/D3-1"
        ws[f"I{r}"] = "=Tabel1[[#This Row],[Tesla]]/E3-1"
        ws[f"J{r}"] = "=AVERAGE(Tabel15[[#This Row],[LVMH]:[Tesla]])"
        ws[f"L{r}"], ws[f"M{r}"] = sp, "=Tabel5[[#This Row],[S&P]]/L3-1"
    last = 4
    if empty_last:  # Tim's sheet: a dated row without prices yet
        ws["C5"] = datetime(2026, 10, 15)
        ws["G5"] = datetime(2026, 10, 15)
        ws["H5"] = "=Tabel1[[#This Row],[LVMH]]/D6"  # the stray formula from Tim's sheet
        last = 5
    ws.add_table(Table(displayName="Tabel1", ref=f"C2:E{last}"))
    ws.add_table(Table(displayName="Tabel15", ref=f"G2:J{last}"))
    ws.add_table(Table(displayName="Tabel5", ref="L2:M4"))
    chart = LineChart()
    chart.add_data(Reference(ws, min_col=4, min_row=2, max_row=last), titles_from_data=True)
    ws.add_chart(chart, "O2")
    wb.save(path)


def test_prices_on_uses_last_close_before_the_15th():
    seen = []

    def fetch(ticker, start, end):
        seen.append((ticker, start, end))
        return {date(2026, 11, 13): 10.123, date(2026, 11, 16): 99.0}  # the 15th is a Sunday

    prices = inv.prices_on(date(2026, 11, 15), fetch)
    assert prices["Tesla"] == 10.12 and prices["S&P"] == 10.123
    assert len(seen) == len(inv.LISTINGS) and seen[0][1] == date(2026, 11, 8)


def test_prices_on_refuses_when_a_listing_has_no_price():
    with pytest.raises(inv.InvestError):
        inv.prices_on(date(2026, 11, 15), lambda t, s, e: {} if t == "PLTR" else {date(2026, 11, 14): 1.0})


def test_fill_existing_empty_row_then_new_row(tmp_path):
    xlsx = tmp_path / "w.xlsx"
    make_workbook(xlsx)
    assert inv.due_dates(xlsx, date(2026, 12, 16)) == [date(2026, 10, 15), date(2026, 11, 15), date(2026, 12, 15)]
    assert inv.due_dates(xlsx, date(2026, 12, 15)) == [date(2026, 10, 15), date(2026, 11, 15)]
    row, _ = inv.fill(xlsx, date(2026, 10, 15), {"LVMH": 120, "Tesla": 150, "S&P": 60.5}, tmp_path / "bak")
    assert row == 5
    row, _ = inv.fill(xlsx, date(2026, 11, 15), {"LVMH": 90, "Tesla": 300, "S&P": 66.0}, tmp_path / "bak")
    assert row == 6
    wb = load_workbook(xlsx)
    ws = wb["Invest"]
    assert ws["C6"].value == datetime(2026, 11, 15) and ws["G6"].value == datetime(2026, 11, 15)
    assert ws["H5"].value == "=Tabel1[[#This Row],[LVMH]]/D3-1"  # stray formula replaced
    assert ws["J6"].value == "=AVERAGE(Tabel15[[#This Row],[LVMH]:[Tesla]])"
    assert ws.tables["Tabel1"].ref == "C2:E6" and ws.tables["Tabel15"].ref == "G2:J6"
    assert ws.tables["Tabel5"].ref == "L2:M6"
    vals = load_workbook(xlsx, data_only=True)["Invest"]
    assert vals["H6"].value == pytest.approx(-0.1) and vals["I6"].value == pytest.approx(0.5)
    assert vals["J6"].value == pytest.approx(0.2) and vals["M6"].value == pytest.approx(0.32)
    with zipfile.ZipFile(xlsx) as z:
        chart = next(n for n in z.namelist() if n.startswith("xl/charts/chart"))
        assert "$D$3:$D$6" in z.read(chart).decode()
    assert inv.due_dates(xlsx, date(2026, 12, 16)) == [date(2026, 12, 15)]


def test_fill_refuses_twice_and_gaps(tmp_path):
    xlsx = tmp_path / "w.xlsx"
    make_workbook(xlsx, empty_last=False)
    p = {"LVMH": 1, "Tesla": 1, "S&P": 1}
    with pytest.raises(inv.InvestError):
        inv.fill(xlsx, date(2026, 9, 15), p, tmp_path / "bak")
    with pytest.raises(inv.InvestError):
        inv.fill(xlsx, date(2026, 11, 15), p, tmp_path / "bak")
    with pytest.raises(inv.InvestError):
        inv.fill(xlsx, date(2026, 10, 14), p, tmp_path / "bak")


def test_redate_and_jumps(tmp_path):
    xlsx = tmp_path / "w.xlsx"
    make_workbook(xlsx)
    inv.redate(xlsx, 4, date(2026, 9, 16), tmp_path / "bak")
    assert load_workbook(xlsx)["Invest"]["C4"].value == datetime(2026, 9, 16)
    with pytest.raises(inv.InvestError):
        inv.redate(xlsx, 9, date(2026, 9, 15), tmp_path / "bak")
    warn = inv.jumps(xlsx, date(2026, 10, 15), {"LVMH": 200, "Tesla": 190, "S&P": 56.0})
    assert warn == ["LVMH: 110 -> 200 (+82%)"]
