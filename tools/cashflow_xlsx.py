"""Write a month into Tim's personal cashflow workbook without losing anything.

openpyxl drops charts it did not create, and Tim's workbook has five of them, so
this module patches the sheet XML inside the .xlsx zip directly: only the cells,
table ranges and chart ranges that change are touched; every other part is copied
byte for byte. The calc chain is removed and a full recalculation is requested,
so Excel rebuilds every cached value when Tim opens the file.
"""

from __future__ import annotations

import html
import re
import shutil
import zipfile
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook

SHEET = "Cashflow"
INCOME_TABLE = "Tabel3"
EXPENSE_TABLE = "Tabel2"
ASSET_TABLE = "Tabel6"
ASSET_COLUMNS = ["BTC", "Degiro", "Spaarrekening", "Rekening", "Cash"]
INCOME_COLUMNS = ["Sint Jacob", "Bilboa", "Friethoes", "overig", "Overheid"]
EXPENSE_COLUMNS = ["Invest", "Abbonementen", "Rest"]
EXCEL_EPOCH = date(1899, 12, 30)


class WorkbookError(Exception):
    """The workbook does not look like Tim's cashflow layout; nothing is written."""


@dataclass
class CellWrite:
    """One cell to write: a plain number or a formula (without '=')."""
    column: str  # table column name, e.g. "Rest"
    value: float | None = None
    formula: str | None = None


def col_to_idx(col: str) -> int:
    n = 0
    for ch in col:
        n = n * 26 + ord(ch) - 64
    return n


def idx_to_col(i: int) -> str:
    s = ""
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def split_ref(ref: str) -> tuple[str, int]:
    m = re.fullmatch(r"([A-Z]+)(\d+)", ref)
    if not m:
        raise WorkbookError(f"Unexpected cell reference {ref}")
    return m.group(1), int(m.group(2))


def to_serial(d: date) -> int:
    return (d - EXCEL_EPOCH).days


@dataclass
class TableInfo:
    name: str
    path: str  # zip path of the table xml
    first_col: str
    last_col: str
    header_row: int
    last_row: int
    columns: list[str]

    def col_letter(self, name: str) -> str:
        if name not in self.columns:
            raise WorkbookError(f"Column '{name}' not found in {self.name}: {self.columns}")
        return idx_to_col(col_to_idx(self.first_col) + self.columns.index(name))


def _read(z: zipfile.ZipFile, name: str) -> str:
    return z.read(name).decode("utf-8")


def _sheet_path(z: zipfile.ZipFile, sheet: str) -> str:
    wb = _read(z, "xl/workbook.xml")
    tag = next((t for t in re.findall(r"<(?:\w+:)?sheet\s[^>]*>", wb) if f'name="{sheet}"' in t), None)
    m = re.search(r':id="([^"]+)"', tag) if tag else None
    if not m:
        raise WorkbookError(f"Sheet '{sheet}' not found")
    rels = _read(z, "xl/_rels/workbook.xml.rels")
    t = re.search(rf'Id="{m.group(1)}"[^>]*Target="([^"]+)"', rels) or \
        re.search(rf'Target="([^"]+)"[^>]*Id="{m.group(1)}"', rels)
    if not t:
        raise WorkbookError("Sheet relationship not found")
    return "xl/" + t.group(1).lstrip("/").removeprefix("xl/")


def _tables(z: zipfile.ZipFile) -> dict[str, TableInfo]:
    out: dict[str, TableInfo] = {}
    for name in z.namelist():
        if not re.fullmatch(r"xl/tables/table\d+\.xml", name):
            continue
        xml = _read(z, name)
        dn = re.search(r'displayName="([^"]+)"', xml)
        ref = re.search(r'<table [^>]*\bref="([A-Z]+)(\d+):([A-Z]+)(\d+)"', xml)
        if not dn or not ref:
            continue
        cols = [html.unescape(c) for c in re.findall(r'<tableColumn [^>]*name="([^"]+)"', xml)]
        out[dn.group(1)] = TableInfo(dn.group(1), name, ref.group(1), ref.group(3), int(ref.group(2)),
                                     int(ref.group(4)), cols)
    return out


# --- sheet XML helpers -----------------------------------------------------------

def _row_span(xml: str, r: int) -> tuple[int, int] | None:
    m = re.search(rf'<row r="{r}"(?:\s[^>]*?)?(?:/>|>.*?</row>)', xml, flags=re.S)
    return (m.start(), m.end()) if m else None


def _cell_style(xml: str, ref: str) -> str | None:
    m = re.search(rf'<c r="{ref}"(?:\s[^>]*?)?\ss="(\d+)"', xml)
    return m.group(1) if m else None


def _cell_formula(xml: str, ref: str) -> str | None:
    m = re.search(rf'<c r="{ref}"(?:\s[^>/]*)?>(.*?)</c>', xml, flags=re.S)
    if not m:
        return None
    f = re.search(r"<f>(.*?)</f>", m.group(1), flags=re.S)
    return f.group(1) if f else None


def _cell_xml(ref: str, style: str | None, value: float | int | None, formula: str | None) -> str:
    s = f' s="{style}"' if style else ""
    if formula is not None:
        return f'<c r="{ref}"{s}><f>{formula}</f></c>'
    if value is None:
        return f'<c r="{ref}"{s}/>'
    v = repr(float(value)) if not float(value).is_integer() else str(int(value))
    return f'<c r="{ref}"{s}><v>{v}</v></c>'


def set_cell(xml: str, ref: str, *, value: float | int | None = None, formula: str | None = None,
             style: str | None = None) -> str:
    """Put one cell into the sheet XML, keeping its existing style unless one is given."""
    col, r = split_ref(ref)
    style = style or _cell_style(xml, ref)
    new_cell = _cell_xml(ref, style, value, formula)
    span = _row_span(xml, r)
    if span is None:
        new_row = f'<row r="{r}">{new_cell}</row>'
        later = [m for m in re.finditer(r'<row r="(\d+)"', xml) if int(m.group(1)) > r]
        if later:
            pos = later[0].start()
        else:
            pos = xml.index("</sheetData>")
        return xml[:pos] + new_row + xml[pos:]
    start, end = span
    row = xml[start:end]
    if row.endswith("/>") and "</row>" not in row:
        row = row[:-2] + "></row>"
    existing = re.search(rf'<c r="{ref}"(?:\s[^>]*?)?(?:/>|>.*?</c>)', row, flags=re.S)
    if existing:
        row = row[:existing.start()] + new_cell + row[existing.end():]
    else:
        cells = list(re.finditer(r'<c r="([A-Z]+)\d+"', row))
        after = [c for c in cells if col_to_idx(c.group(1)) > col_to_idx(col)]
        pos = after[0].start() if after else row.rindex("</row>")
        row = row[:pos] + new_cell + row[pos:]
    return xml[:start] + row + xml[end:]


# --- reading -----------------------------------------------------------------------

def month_rows(path: Path) -> dict[str, dict[str, int]]:
    """Map 'YYYY-MM' to its sheet row in the income and expense tables."""
    with zipfile.ZipFile(path) as z:
        tables = _tables(z)
    wb = load_workbook(path)  # read only: openpyxl never saves this file
    ws = wb[SHEET]
    out: dict[str, dict[str, int]] = {}
    for key, tname in (("income", INCOME_TABLE), ("expense", EXPENSE_TABLE)):
        t = tables.get(tname)
        if t is None:
            raise WorkbookError(f"Table {tname} not found")
        for r in range(t.header_row + 1, t.last_row + 1):
            v = ws[f"{t.first_col}{r}"].value
            if isinstance(v, datetime):
                out.setdefault(v.strftime("%Y-%m"), {})[key] = r
    return out


def current_values(path: Path, month: str) -> dict[str, object]:
    """Current content (value or formula) per table column for one month row."""
    with zipfile.ZipFile(path) as z:
        tables = _tables(z)
    rows = month_rows(path).get(month)
    if not rows:
        return {}
    ws = load_workbook(path)[SHEET]
    out: dict[str, object] = {}
    for key, tname, names in (("income", INCOME_TABLE, INCOME_COLUMNS), ("expense", EXPENSE_TABLE, EXPENSE_COLUMNS)):
        if key in rows:
            for n in names:
                out[n] = ws[f"{tables[tname].col_letter(n)}{rows[key]}"].value
    return out


def last_month(path: Path) -> str:
    return max(m for m, r in month_rows(path).items() if "income" in r and "expense" in r)


# --- writing -----------------------------------------------------------------------

def _extend_table(xml: str, t: TableInfo, new_last: int) -> str:
    old = f"{t.first_col}{t.header_row}:{t.last_col}{t.last_row}"
    new = f"{t.first_col}{t.header_row}:{t.last_col}{new_last}"
    return xml.replace(f'ref="{old}"', f'ref="{new}"')


def _extend_charts(files: dict[str, str], tables: list[TableInfo], old_last: int, new_last: int,
                   sheet: str = SHEET) -> None:
    letters = {idx_to_col(i) for t in tables for i in range(col_to_idx(t.first_col), col_to_idx(t.last_col) + 1)}
    pat = re.compile(rf"((?:'{sheet}'|{sheet})!)\$([A-Z]+)\$(\d+):\$([A-Z]+)\${old_last}\b")

    def fix(m: re.Match[str]) -> str:
        if m.group(2) == m.group(4) and m.group(2) in letters:
            return f"{m.group(1)}${m.group(2)}${m.group(3)}:${m.group(4)}${new_last}"
        return m.group(0)

    for name in list(files):
        if name.startswith("xl/charts/chart") and name.endswith(".xml"):
            files[name] = pat.sub(fix, files[name])


def _drop_calc_chain(files: dict[str, str], removed: set[str]) -> None:
    if "xl/calcChain.xml" not in files:
        return
    removed.add("xl/calcChain.xml")
    files["xl/_rels/workbook.xml.rels"] = re.sub(r'<Relationship [^>]*Target="calcChain.xml"/>', "",
                                                 files["xl/_rels/workbook.xml.rels"])
    files["[Content_Types].xml"] = re.sub(r'<Override PartName="/xl/calcChain.xml"[^>]*/>', "",
                                          files["[Content_Types].xml"])


def _force_recalc(files: dict[str, str]) -> None:
    wb = files["xl/workbook.xml"]
    if "fullCalcOnLoad" not in wb:
        if "<calcPr" in wb:
            wb = wb.replace("<calcPr", '<calcPr fullCalcOnLoad="1"', 1)
        else:
            wb = wb.replace("</workbook>", '<calcPr fullCalcOnLoad="1"/></workbook>')
    files["xl/workbook.xml"] = wb


_CELL_RE = re.compile(r'<c r="([A-Z]+\d+)"((?:\s[^>/]*)?)>(.*?)</c>', re.S)
_STRUCT_RE = re.compile(r"(Tabel\d+)\[\[#This Row\],\[([^\]]+)\]\]")
_STRUCT_SPAN_RE = re.compile(r"(Tabel\d+)\[\[#This Row\],\[([^\]]+)\]:\[([^\]]+)\]\]")
_RANGE_RE = re.compile(r"(?<![A-Za-z$])\$?([A-Z]{1,3})\$?(\d+):\$?([A-Z]{1,3})\$?(\d+)")
_REF_RE = re.compile(r"(?<![A-Za-z$])\$?([A-Z]{1,3})\$?(\d+)(?![\d(])")
_SAFE_RE = re.compile(r"^[\d.+\-*/(),\s]*$")


def _fmt(v: float) -> str:
    return str(int(v)) if float(v).is_integer() else repr(round(float(v), 10))


def _evaluate(formula: str, row: int, values: dict[str, float], tables: dict[str, TableInfo]) -> float | None:
    """Evaluate the simple formulas Tim uses (+ - * /, SUM, AVERAGE, cell refs, this-row table refs)."""
    formula = html.unescape(formula)  # read from XML: S&amp;P
    if "!" in formula:
        return None

    def struct(m: re.Match[str]) -> str:
        t = tables.get(m.group(1))
        if t is None or m.group(2) not in t.columns:
            raise KeyError(m.group(0))
        return f"{t.col_letter(m.group(2))}{row}"

    def span(m: re.Match[str]) -> str:
        t = tables.get(m.group(1))
        if t is None or m.group(2) not in t.columns or m.group(3) not in t.columns:
            raise KeyError(m.group(0))
        return f"{t.col_letter(m.group(2))}{row}:{t.col_letter(m.group(3))}{row}"

    try:
        expr = _STRUCT_RE.sub(struct, _STRUCT_SPAN_RE.sub(span, formula))
    except KeyError:
        return None

    def rng(m: re.Match[str]) -> str:
        c1, r1, c2, r2 = col_to_idx(m.group(1)), int(m.group(2)), col_to_idx(m.group(3)), int(m.group(4))
        refs = [f"{idx_to_col(c)}{r}" for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)]
        return ",".join(f"({values[x]:.12f})" for x in refs if x in values)  # blanks skipped, as Excel

    expr = _RANGE_RE.sub(rng, expr)
    expr = _REF_RE.sub(lambda m: f"({values.get(m.group(1) + m.group(2), 0.0):.12f})", expr)
    expr = expr.replace("AVERAGE(", "\x01(").replace("SUM(", "\x02(")
    if not _SAFE_RE.match(expr.replace("\x01", "").replace("\x02", "")):
        return None

    def avg(*a: float) -> float:
        return sum(a) / len(a)

    def total(*a: float) -> float:
        return sum(a)

    try:
        return float(eval(expr.replace("\x01", "_avg").replace("\x02", "_sum"),  # noqa: S307 (checked above)
                          {"__builtins__": {}}, {"_avg": avg, "_sum": total}))
    except (SyntaxError, ZeroDivisionError, TypeError, NameError):
        return None


def _numeric(attrs: str) -> bool:
    t = re.search(r'\bt="([^"]*)"', attrs)
    return t is None or t.group(1) == "n"


def recalc(sheet: str, tables: dict[str, TableInfo]) -> str:
    """Store fresh results with every formula, so viewers that do not calculate (Quick Look,
    Protected View) still show the numbers; Excel recalculates anyway on load."""
    values: dict[str, float] = {}
    formulas: dict[str, str] = {}
    for m in _CELL_RE.finditer(sheet):
        ref, attrs, body = m.groups()
        f = re.search(r"<f>(.*?)</f>", body, re.S)
        if f:
            formulas[ref] = f.group(1)
        v = re.search(r"<v>([^<]*)</v>", body)
        if v and _numeric(attrs):
            try:
                values[ref] = float(v.group(1))
            except ValueError:
                pass
    for _ in range(20):  # dependencies are shallow; repeat until nothing changes
        changed = False
        for ref, f in formulas.items():
            r = split_ref(ref)[1]
            res = _evaluate(f, r, values, tables)
            if res is not None and (ref not in values or abs(values[ref] - res) > 1e-9):
                values[ref] = res
                changed = True
        if not changed:
            break

    def put(m: re.Match[str]) -> str:
        ref, attrs, body = m.groups()
        if ref not in formulas or ref not in values or not _numeric(attrs):
            return m.group(0)
        f = re.search(r"<f>.*?</f>", body, re.S).group(0)
        return f'<c r="{ref}"{attrs}>{f}<v>{_fmt(values[ref])}</v></c>'

    return _CELL_RE.sub(put, sheet)


def _save(path: Path, names: list[str], files: dict[str, str], binary: dict[str, bytes], backup_dir: Path) -> Path:
    removed: set[str] = set()
    _drop_calc_chain(files, removed)
    _force_recalc(files)
    backup_dir.mkdir(parents=True, exist_ok=True)
    backup = backup_dir / f"{path.stem}_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
    if not backup.exists():  # same second: keep the oldest, true original
        shutil.copy2(path, backup)
    tmp = path.with_suffix(".tmp.xlsx")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as out:
        for n in names:
            if n not in removed:
                out.writestr(n, files[n] if n in files else binary[n])
    tmp.replace(path)
    return backup


def write_assets(path: Path, month: str, values: dict[str, float], backup_dir: Path) -> Path:
    """Fill Tim's 'Bezittingen' (Tabel6) for a month row that already exists; the total keeps its formula."""
    with zipfile.ZipFile(path) as z:
        tables = _tables(z)
        sheet_path = _sheet_path(z, SHEET)
        names = z.namelist()
        text_parts = {n for n in names if n.endswith(".xml") or n.endswith(".rels")}
        files = {n: _read(z, n) for n in text_parts}
        binary = {n: z.read(n) for n in names if n not in text_parts}
    t = tables.get(ASSET_TABLE)
    if t is None:
        raise WorkbookError(f"Table {ASSET_TABLE} not found")
    ws = load_workbook(path)[SHEET]
    row = next((r for r in range(t.header_row + 1, t.last_row + 1)
                if isinstance(ws[f"{t.first_col}{r}"].value, datetime)
                and ws[f"{t.first_col}{r}"].value.strftime("%Y-%m") == month), None)
    if row is None:
        raise WorkbookError(f"No 'Bezittingen' row for {month}")
    sheet = files[sheet_path]
    for name, v in values.items():
        letter = t.col_letter(name)
        # The row above decides the number format: an empty cell may carry a stray date style.
        style = _cell_style(sheet, f"{letter}{row - 1}") or _cell_style(sheet, f"{letter}{row}")
        sheet = set_cell(sheet, f"{letter}{row}", value=v, style=style)
    total = t.col_letter("Totaal")
    if _cell_formula(sheet, f"{total}{row}") is None:
        f = _cell_formula(sheet, f"{total}{row - 1}")
        if f:
            sheet = set_cell(sheet, f"{total}{row}", formula=f,
                             style=_cell_style(sheet, f"{total}{row - 1}"))
    files[sheet_path] = recalc(sheet, tables)
    return _save(path, names, files, binary, backup_dir)


def write_month(path: Path, month: str, writes: list[CellWrite], backup_dir: Path) -> Path:
    """Write cells for one month; a missing month row is added right below the last one.

    Returns the backup path. Raises WorkbookError (and writes nothing) if the layout is off.
    """
    rows = month_rows(path)
    with zipfile.ZipFile(path) as z:
        tables = _tables(z)
        sheet_path = _sheet_path(z, SHEET)
        names = z.namelist()
        text_parts = {n for n in names if n.endswith(".xml") or n.endswith(".rels")}
        files = {n: _read(z, n) for n in text_parts}
        binary = {n: z.read(n) for n in names if n not in text_parts}
    inc, exp = tables[INCOME_TABLE], tables[EXPENSE_TABLE]
    if inc.last_row != exp.last_row:
        raise WorkbookError("Income and expense tables end on different rows")
    sheet = files[sheet_path]

    if month in rows:
        r_inc, r_exp = rows[month]["income"], rows[month]["expense"]
    else:
        prev = inc.last_row
        prev_month = date.fromisoformat(last_month(path) + "-01")
        expected = date(prev_month.year + prev_month.month // 12, prev_month.month % 12 + 1, 1)
        if date.fromisoformat(month + "-01") != expected:
            raise WorkbookError(f"New month must be {expected:%Y-%m} (next after the last row), got {month}")
        new = prev + 1
        serial = to_serial(expected)
        for t, value_cols in ((inc, INCOME_COLUMNS), (exp, EXPENSE_COLUMNS)):
            date_col = t.first_col
            sheet = set_cell(sheet, f"{date_col}{new}", value=serial, style=_cell_style(sheet, f"{date_col}{prev}"))
            for n in t.columns[1:]:
                letter = t.col_letter(n)
                style = _cell_style(sheet, f"{letter}{prev}")
                if n in value_cols:
                    sheet = set_cell(sheet, f"{letter}{new}", value=0, style=style)
                else:  # totals and the bank balance: same formula as the row above
                    f = _cell_formula(sheet, f"{letter}{prev}")
                    sheet = set_cell(sheet, f"{letter}{new}", formula=f, style=style) if f else \
                        set_cell(sheet, f"{letter}{new}", style=style)
            files[t.path] = _extend_table(files[t.path], t, new)
        _extend_charts(files, [inc, exp], prev, new)
        r_inc = r_exp = new

    for w in writes:
        if w.column in INCOME_COLUMNS:
            ref = f"{inc.col_letter(w.column)}{r_inc}"
        elif w.column in EXPENSE_COLUMNS:
            ref = f"{exp.col_letter(w.column)}{r_exp}"
        else:
            raise WorkbookError(f"Unknown column {w.column}")
        sheet = set_cell(sheet, ref, value=w.value, formula=w.formula)

    files[sheet_path] = recalc(sheet, tables)
    return _save(path, names, files, binary, backup_dir)
