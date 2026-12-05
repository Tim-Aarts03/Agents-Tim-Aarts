import zipfile
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.worksheet.table import Table

from tools import cashflow as cf
from tools import cashflow_xlsx as cx

RULES = cf.Rules.model_validate({
    "savings": ["oranje spaarrekening"],
    "health_premium": ["zorgverzekeraar"],
    "health_allowance": ["zorgtoeslag"],
    "income": {"Bilboa": ["bilboa"], "Sint Jacob": ["sint jacob"], "Friethoes": ["friethoes"],
               "Overheid": ["belastingdienst"]},
    "expense": {"Invest": ["flatex"], "Abbonementen": ["odido", "kosten ing go"]},
    "expected_incasso": ["ov-chipkaart"],
})

AF = """Afschrift Betaalrekening
Periode
01-11-2026 t/m 30-11-2026
Totaal af (EUR)
2.162,45
Totaal bij (EUR)
0,00
Geboekt op Naam / Omschrijving / Mededeling Type Bedrag (EUR)
30-11-2026 ZORGVERZEKERAAR TEST UA Incasso -129,45
Omschrijving: December 2026
Valutadatum: 30-11-2026
29-11-2026 BAKKERIJ TEST HAARLEM NLD Betaalautomaat -3,50
Kaartnr: 1234
Dit product valt onder het depositogarantiestelsel.
Pagina 1 van 2
Afschrift Betaalrekening
Geboekt op Naam / Omschrijving / Mededeling Type Bedrag (EUR)
20-11-2026 TLS BV inzake OV-Chipkaart Incasso -10,00
Omschrijving: Automatisch opladen
18-11-2026 Onbekend Abonnement BV Incasso -9,99
16-11-2026 Flatex Bank AG iDEAL | Wero -300,00
16-11-2026 ODIDO NETHERLANDS B.V. Incasso -16,12
12-11-2026 Kosten ING Go Diversen -4,00
03-11-2026 Naar Oranje spaarrekening D1 Online bankieren -1.689,39
"""

BIJ = """Afschrift Betaalrekening
Periode
01-11-2026 t/m 30-11-2026
Totaal af (EUR)
0,00
Totaal bij (EUR)
2.394,54
Geboekt op Naam / Omschrijving / Mededeling Type Bedrag (EUR)
27-11-2026 Familie Test Online bankieren +15,00
Omschrijving: Bol kaart
20-11-2026 Belastingdienst Overschrijving +130,00
Omschrijving: VOORSCHOT ZORGTOESLAG 2026
16-11-2026 Van Oranje spaarrekening D1 Online bankieren +1.000,00
02-11-2026 Bilboa B.V. Overschrijving +1.249,54
Omschrijving: Salary for October
2026
"""


def statement() -> cf.Statement:
    return cf.merge([cf.parse_text(AF), cf.parse_text(BIJ)])


def test_parse_reads_every_transaction_and_checks_totals():
    st = statement()
    assert (st.start, st.end) == (date(2026, 11, 1), date(2026, 11, 30))
    assert len(st.txs) == 12
    flatex = next(t for t in st.txs if t.name == "Flatex Bank AG")
    assert flatex.kind == "iDEAL | Wero" and flatex.amount == Decimal("-300.00")
    assert "Salary for October 2026" in next(t for t in st.txs if t.name == "Bilboa B.V.").details


def test_parse_refuses_when_a_transaction_is_missed():
    broken = AF.replace("29-11-2026 BAKKERIJ TEST HAARLEM NLD Betaalautomaat -3,50\n", "")
    with pytest.raises(cf.ParseError):
        cf.merge([cf.parse_text(broken)])


def test_parse_refuses_different_months():
    other = BIJ.replace("01-11-2026 t/m 30-11-2026", "01-10-2026 t/m 31-10-2026")
    with pytest.raises(cf.ParseError):
        cf.merge([cf.parse_text(AF), cf.parse_text(other)])


def test_classify_follows_tims_rules():
    plan = cf.classify(statement(), RULES)
    cols = {k: [t.name for t in v] for k, v in plan.columns.items()}
    # Salary goes to the month it is for, not the month it is paid.
    assert cols[("2026-10", "Bilboa")] == ["Bilboa B.V."]
    assert cols[("2026-11", "Invest")] == ["Flatex Bank AG"]
    assert cols[("2026-11", "Abbonementen")] == ["ODIDO NETHERLANDS B.V.", "Kosten ING Go"]
    assert cols[("2026-11", "overig")] == ["Familie Test"]
    # Savings and health insurance are left out; only the difference counts.
    excluded = [t.name for t, _ in plan.excluded]
    assert "Naar Oranje spaarrekening D1" in excluded and "Van Oranje spaarrekening D1" in excluded
    assert "ZORGVERZEKERAAR TEST UA" in excluded and "Belastingdienst" in excluded
    assert plan.extra == {("2026-11", "Overheid"): Decimal("0.55")}
    flagged = {t.name for t, _ in plan.flagged}
    assert flagged == {"Onbekend Abonnement BV", "Familie Test"}


def test_negative_health_difference_goes_to_rest():
    txt = BIJ.replace("+130,00", "+128,00").replace("2.394,54", "2.392,54")
    plan = cf.classify(cf.merge([cf.parse_text(AF), cf.parse_text(txt)]), RULES)
    assert plan.extra == {("2026-11", "Rest"): Decimal("-1.45")}


def test_cell_formula_in_tims_style():
    plan = cf.classify(statement(), RULES)
    w = {(m, c): (total, shown) for m, items in cf.writes(plan).items() for c, total, _w, shown in items}
    assert w[("2026-11", "Rest")] == (Decimal("-23.49"), "=-3.5-10-9.99")
    assert w[("2026-11", "Invest")] == (Decimal("-300.00"), "-300")
    assert w[("2026-11", "Overheid")] == (Decimal("0.55"), "0.55")
    assert w[("2026-10", "Bilboa")] == (Decimal("1249.54"), "1249.54")


# --- workbook ------------------------------------------------------------------------

def make_workbook(path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Cashflow"
    ws.append(["Inkomsten"])
    ws["A2"], ws["I2"] = "Datum", "Datum"
    for i, h in enumerate(["Sint Jacob", "Bilboa", "Friethoes", "overig", "Overheid", "Totaal"]):
        ws.cell(2, 2 + i, h)
    for i, h in enumerate(["Invest", "Abbonementen", "Rest", "Totaal", "Bank"]):
        ws.cell(2, 10 + i, h)
    for r, m in ((3, 9), (4, 10)):
        ws.cell(r, 1, datetime(2026, m, 1))
        ws.cell(r, 9, datetime(2026, m, 1))
        for c in range(2, 7):
            ws.cell(r, c, 0)
        ws.cell(r, 3, "=76*2")
        ws.cell(r, 7, "=Tabel3[[#This Row],[Bilboa]]+Tabel3[[#This Row],[overig]]")
        for c in range(10, 13):
            ws.cell(r, c, -1)
        ws.cell(r, 13, "=Tabel2[[#This Row],[Rest]]+Tabel2[[#This Row],[Invest]]")
        ws.cell(r, 14, "=Tabel3[[#This Row],[Totaal]]+Tabel2[[#This Row],[Totaal]]")
    ws.add_table(Table(displayName="Tabel3", ref="A2:G4"))
    ws.add_table(Table(displayName="Tabel2", ref="I2:N4"))
    chart = BarChart()
    chart.add_data(Reference(ws, min_col=3, min_row=2, max_row=4), titles_from_data=True)
    ws.add_chart(chart, "P2")
    wb.save(path)


def test_write_new_month_keeps_chart_and_extends_tables(tmp_path):
    xlsx = tmp_path / "cash.xlsx"
    make_workbook(xlsx)
    original = xlsx.read_bytes()
    cx.write_month(xlsx, "2026-11", [cx.CellWrite("Rest", formula="-3.5-10"), cx.CellWrite("Overheid", value=0.55)],
                   tmp_path / "bak")
    cx.write_month(xlsx, "2026-10", [cx.CellWrite("Bilboa", value=1249.54)], tmp_path / "bak")
    ws = load_workbook(xlsx)["Cashflow"]
    assert ws["A5"].value == datetime(2026, 11, 1) and ws["I5"].value == datetime(2026, 11, 1)
    assert ws["L5"].value == "=-3.5-10" and ws["F5"].value == 0.55 and ws["J5"].value == 0
    assert ws["G5"].value == "=Tabel3[[#This Row],[Bilboa]]+Tabel3[[#This Row],[overig]]"
    assert ws["N5"].value == "=Tabel3[[#This Row],[Totaal]]+Tabel2[[#This Row],[Totaal]]"
    assert ws["C4"].value == 1249.54  # estimate replaced by the real salary
    assert ws.tables["Tabel3"].ref == "A2:G5" and ws.tables["Tabel2"].ref == "I2:N5"
    with zipfile.ZipFile(xlsx) as z:
        charts = [n for n in z.namelist() if n.startswith("xl/charts/chart")]
        assert charts
        assert "$C$3:$C$5" in z.read(charts[0]).decode()
        assert 'fullCalcOnLoad="1"' in z.read("xl/workbook.xml").decode()
    # Two writes in the same second must not overwrite the backup of the original.
    assert any(b.read_bytes() == original for b in (tmp_path / "bak").iterdir())


def test_write_refuses_a_gap_in_months(tmp_path):
    xlsx = tmp_path / "cash.xlsx"
    make_workbook(xlsx)
    before = xlsx.read_bytes()
    with pytest.raises(cx.WorkbookError):
        cx.write_month(xlsx, "2026-12", [cx.CellWrite("Rest", value=-1)], tmp_path / "bak")
    assert xlsx.read_bytes() == before


def test_set_cell_on_self_closing_row_and_cell():
    xml = '<sheetData><row r="4" spans="1:2"/><row r="5"><c r="B5" s="5"/><c r="D5" s="6"><v>1</v></c></row></sheetData>'
    out = cx.set_cell(xml, "C5", value=2)
    assert '<c r="B5" s="5"/><c r="C5"><v>2</v></c><c r="D5" s="6">' in out
    out = cx.set_cell(out, "B5", formula="1+1")
    assert '<c r="B5" s="5"><f>1+1</f></c>' in out
    out = cx.set_cell(out, "A4", value=1)
    assert '<row r="4" spans="1:2"><c r="A4"><v>1</v></c></row>' in out


def test_preview_refuses_a_month_twice(tmp_path, monkeypatch):
    xlsx = tmp_path / "cash.xlsx"
    make_workbook(xlsx)
    monkeypatch.setattr(cf, "read_pdf", lambda p: cf.parse_text(AF if "af" in p.name else BIJ))
    pdfs = [tmp_path / "af.pdf", tmp_path / "bij.pdf"]
    text, _ = cf.preview(pdfs, xlsx, RULES)
    assert "GEWEIGERD" not in text and "vervangt =76*2" in text
    cf.apply(pdfs, xlsx, RULES, tmp_path / "bak")
    text, _ = cf.preview(pdfs, xlsx, RULES)
    assert "GEWEIGERD" in text
    with pytest.raises(cx.WorkbookError):
        cf.apply(pdfs, xlsx, RULES, tmp_path / "bak")


def test_add_rule(tmp_path):
    p = tmp_path / "rules.json"
    p.write_text(RULES.model_dump_json(), encoding="utf-8")
    cf.add_rule("Abbonementen", "onbekend abonnement", p)
    assert "onbekend abonnement" in cf.load_rules(p).expense["Abbonementen"]
    with pytest.raises(ValueError):
        cf.add_rule("Nonsense", "x", p)


def test_write_assets_fills_existing_row_and_copies_total(tmp_path):
    xlsx = tmp_path / "cash.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "Cashflow"
    for i, h in enumerate(["Datum", "BTC", "Degiro", "Spaarrekening", "Rekening", "Cash", "Totaal"]):
        ws.cell(2, 16 + i, h)
    ws.cell(3, 16, datetime(2026, 10, 1))
    ws.cell(3, 22, "=Tabel6[[#This Row],[BTC]]+Tabel6[[#This Row],[Cash]]")
    ws.cell(4, 16, datetime(2026, 11, 1))
    ws.cell(4, 21, 520)
    ws.add_table(Table(displayName="Tabel6", ref="P2:V4"))
    wb.save(xlsx)
    cx.write_assets(xlsx, "2026-11", {"BTC": 142.47, "Spaarrekening": 31000}, tmp_path / "bak")
    ws = load_workbook(xlsx)["Cashflow"]
    assert ws["Q4"].value == 142.47 and ws["S4"].value == 31000 and ws["U4"].value == 520
    assert ws["V4"].value == "=Tabel6[[#This Row],[BTC]]+Tabel6[[#This Row],[Cash]]"
    with pytest.raises(cx.WorkbookError):
        cx.write_assets(xlsx, "2026-12", {"BTC": 1}, tmp_path / "bak")


def test_written_formulas_carry_their_results(tmp_path):
    # Viewers that do not calculate show an empty cell for a formula without a stored result.
    xlsx = tmp_path / "cash.xlsx"
    make_workbook(xlsx)
    cx.write_month(xlsx, "2026-11", [cx.CellWrite("Rest", formula="-3.5-10"), cx.CellWrite("Bilboa", value=100),
                                     cx.CellWrite("Invest", value=-300)], tmp_path / "bak")
    ws = load_workbook(xlsx, data_only=True)["Cashflow"]
    assert ws["L5"].value == -13.5
    assert ws["M5"].value == -313.5          # Rest + Invest
    assert ws["G5"].value == 100             # Bilboa + overig
    assert ws["N5"].value == -213.5          # income total + expense total
    assert ws["C3"].value == 152             # =76*2 in an untouched row


@pytest.mark.parametrize("formula,expected", [
    ("SUM(A1:B1)", 3.0), ("AVERAGE(A1,B1)", 1.5), ("A1/0", None), ("Other!A1", None),
    ("Tabel9[[#This Row],[X]]", None), ("-4-16.12-27.99", -48.11), ("SUM(-1 - 2)", -3.0),
])
def test_evaluate(formula, expected):
    got = cx._evaluate(formula, 1, {"A1": 1.0, "B1": 2.0}, {})
    assert got == expected or (expected is not None and abs(got - expected) < 1e-9)
