"""Tim's personal monthly cashflow: ING statements (PDF) -> his cashflow workbook.

All parsing, sorting into columns and arithmetic happens here; the agent only runs
the commands, shows Tim the preview and asks about flagged items.

Rules from Tim (2026-12-05):
- Transfers to/from his own savings account are left out.
- Health insurance premium and the health-care allowance (zorgtoeslag) are left
  out; only their difference is booked (positive: Overheid, negative: Rest).
- Salary from Bilboa belongs to the month it is for ("Salary for October 2026"
  goes in the October row), not the month it is paid.
- The 'Bezittingen' columns (BTC, Degiro, savings, account, cash) are Tim's own.

Usage:
    python -m tools.cashflow preview <pdf>... [--out output/cashflow/preview_2026-11.md]
    python -m tools.cashflow apply <pdf>... --approved
    python -m tools.cashflow rule <column> "<text to match>"
    python -m tools.cashflow set 2026-11 Bilboa 1341.30   # an amount Tim gives himself
    python -m tools.cashflow assets 2026-11 --btc 142.47 --degiro 4621   # only when Tim gives them
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel

from tools import cashflow_xlsx as cx

WORKBOOK = Path("knowledge/private_cashflow.xlsx")
RULES_FILE = Path("knowledge/private_cashflow_rules.json")
BACKUP_DIR = Path("knowledge/private_cashflow_backups")

MONTHS_EN = ["january", "february", "march", "april", "may", "june", "july", "august",
             "september", "october", "november", "december"]
MONTHS_NL = ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus",
             "september", "oktober", "november", "december"]
TYPES = ["iDEAL | Wero", "Betaalautomaat", "Online bankieren", "Overschrijving", "Incasso",
         "Geldautomaat", "Diversen", "Verzamelbetaling", "Wero"]
HEADER = re.compile(r"^(\d{2}-\d{2}-\d{4}) (.+?) ([+-]\d{1,3}(?:\.\d{3})*,\d{2})\s*$")
PERIOD = re.compile(r"(\d{2}-\d{2}-\d{4}) t/m (\d{2}-\d{2}-\d{4})")
FOOTER = ("Dit product valt onder", "ING Bank N.V.", "Pagina ", "A-PAYPS01", "Afschrift Betaalrekening",
          "Rekeningnummer", "Periode", "NL60 INGB", "Geboekt op Naam")


class Rules(BaseModel):
    """Tim's sorting rules; text matches are case-insensitive on name + description."""
    savings: list[str]
    health_premium: list[str]
    health_allowance: list[str]
    salary_employer: str = "Bilboa"
    income: dict[str, list[str]]
    income_default: str = "overig"
    expense: dict[str, list[str]]
    expense_default: str = "Rest"
    expected_incasso: list[str] = []  # direct debits that are fine in Rest without asking
    review: list[str] = []            # always ask Tim
    large_rest: float = 250.0         # Rest items above this are flagged


@dataclass
class Tx:
    booked: date
    name: str
    kind: str
    amount: Decimal
    details: str = ""

    @property
    def text(self) -> str:
        return f"{self.name} {self.details}".lower()

    def label(self) -> str:
        return f"{self.booked:%d-%m} {self.name} {fmt_eur(self.amount)}"


@dataclass
class Statement:
    start: date
    end: date
    total_out: Decimal | None
    total_in: Decimal | None
    txs: list[Tx]


class ParseError(Exception):
    pass


def to_dec(s: str) -> Decimal:
    return Decimal(s.replace(".", "").replace(",", "."))


def fmt_eur(d: Decimal) -> str:
    sign = "-" if d < 0 else "+"
    whole, frac = f"{abs(d):.2f}".split(".")
    whole = f"{int(whole):,}".replace(",", ".")
    return f"{sign}€{whole},{frac}"


def num(d: Decimal) -> str:
    """Amount as Tim writes it in a formula: 3.5, 16.12, 300."""
    s = f"{abs(d):f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s


def _dmy(s: str) -> date:
    return datetime.strptime(s, "%d-%m-%Y").date()


def parse_text(text: str) -> Statement:
    """Parse the text of one ING 'Afschrift Betaalrekening'."""
    lines = [ln.rstrip() for ln in text.splitlines()]
    pm = next((PERIOD.search(ln) for ln in lines if PERIOD.search(ln)), None)
    if not pm:
        raise ParseError("No statement period found")
    totals: dict[str, Decimal] = {}
    for i, ln in enumerate(lines[:-1]):
        for key in ("Totaal af", "Totaal bij"):
            if ln.startswith(key) and key not in totals and re.fullmatch(r"[\d.]+,\d{2}", lines[i + 1].strip()):
                totals[key] = to_dec(lines[i + 1].strip())
    txs: list[Tx] = []
    for ln in lines:
        m = HEADER.match(ln.strip())
        if m and not ln.strip().startswith(("Valutadatum", "Datum")):
            rest = m.group(2)
            kind = next((t for t in TYPES if rest.endswith(" " + t)), "")
            name = rest[: -len(kind) - 1] if kind else rest
            txs.append(Tx(_dmy(m.group(1)), name.strip(), kind, to_dec(m.group(3))))
        elif txs and ln.strip() and not ln.strip().startswith(FOOTER):
            txs[-1].details += " " + " ".join(ln.split())
    return Statement(_dmy(pm.group(1)), _dmy(pm.group(2)), totals.get("Totaal af"), totals.get("Totaal bij"), txs)


def read_pdf(path: Path) -> Statement:
    from pypdf import PdfReader
    reader = PdfReader(str(path))
    return parse_text("\n".join(p.extract_text() or "" for p in reader.pages))


def merge(statements: list[Statement]) -> Statement:
    """Combine the 'af' and 'bij' exports of the same month and check them against their totals."""
    if not statements:
        raise ParseError("No statements given")
    periods = {(s.start, s.end) for s in statements}
    if len(periods) != 1:
        raise ParseError(f"Statements cover different periods: {sorted(periods)}")
    for s in statements:
        out = -sum((t.amount for t in s.txs if t.amount < 0), Decimal(0))
        inn = sum((t.amount for t in s.txs if t.amount > 0), Decimal(0))
        if s.total_out is not None and out != s.total_out:
            raise ParseError(f"Read {out} out, statement says {s.total_out}: a transaction was missed")
        if s.total_in is not None and inn != s.total_in:
            raise ParseError(f"Read {inn} in, statement says {s.total_in}: a transaction was missed")
    seen: set[tuple] = set()
    txs: list[Tx] = []
    for s in statements:
        for t in s.txs:
            key = (t.booked, t.name, t.amount, t.details)
            if key not in seen:
                seen.add(key)
                txs.append(t)
    start, end = periods.pop()
    if start.day != 1 or (start.year, start.month) != (end.year, end.month):
        raise ParseError("A statement must cover exactly one calendar month")
    return Statement(start, end, None, None, txs)


# --- sorting -----------------------------------------------------------------------

@dataclass
class Plan:
    month: str
    columns: dict[tuple[str, str], list[Tx]] = field(default_factory=lambda: defaultdict(list))  # (month, column)
    extra: dict[tuple[str, str], Decimal] = field(default_factory=dict)  # (month, column) -> health difference
    excluded: list[tuple[Tx, str]] = field(default_factory=list)
    flagged: list[tuple[Tx, str]] = field(default_factory=list)
    health_premium: Decimal = Decimal(0)
    health_allowance: Decimal = Decimal(0)


def _has(t: Tx, needles: list[str]) -> bool:
    return any(n.lower() in t.text for n in needles)


def salary_month(t: Tx) -> str | None:
    m = re.search(r"salar\w* (?:for|over|van)?\s*(\w+)\s+(\d{4})", t.text)
    if not m:
        return None
    word = m.group(1)
    for names in (MONTHS_EN, MONTHS_NL):
        if word in names:
            return f"{m.group(2)}-{names.index(word) + 1:02d}"
    return None


def classify(st: Statement, rules: Rules) -> Plan:
    month = f"{st.start:%Y-%m}"
    plan = Plan(month)
    for t in st.txs:
        if _has(t, rules.savings):
            plan.excluded.append((t, "eigen spaarrekening"))
            continue
        if t.amount < 0 and _has(t, rules.health_premium):
            plan.health_premium += t.amount
            plan.excluded.append((t, "zorgverzekering (alleen verschil telt)"))
            continue
        if t.amount > 0 and _has(t, rules.health_allowance):
            plan.health_allowance += t.amount
            plan.excluded.append((t, "zorgtoeslag (alleen verschil telt)"))
            continue
        if t.amount > 0:
            col = next((c for c, ns in rules.income.items() if _has(t, ns)), None)
            target = month
            if col == rules.salary_employer:
                sm = salary_month(t)
                if sm:
                    target = sm
                else:
                    plan.flagged.append((t, "salaris zonder maand in de omschrijving: geboekt in deze maand"))
            if col is None:
                col = rules.income_default
                plan.flagged.append((t, f"onbekende afzender: staat bij {col}"))
            plan.columns[(target, col)].append(t)
            continue
        col = next((c for c, ns in rules.expense.items() if _has(t, ns)), None)
        if col is None:
            col = rules.expense_default
            if t.kind == "Incasso" and not _has(t, rules.expected_incasso):
                plan.flagged.append((t, "onbekende incasso: abonnement? staat nu bij Rest"))
            elif -t.amount > Decimal(str(rules.large_rest)):
                plan.flagged.append((t, f"groot bedrag: staat nu bij {col}"))
        if _has(t, rules.review):
            plan.flagged.append((t, "staat op de controlelijst"))
        plan.columns[(month, col)].append(t)
    diff = plan.health_premium + plan.health_allowance
    if diff:
        col = "Overheid" if diff > 0 else rules.expense_default
        plan.extra[(month, col)] = diff
    return plan


def cell_for(txs: list[Tx], extra: Decimal | None) -> tuple[Decimal, cx.CellWrite | None, str]:
    """Total plus the cell to write, as a formula of the separate amounts like Tim does."""
    amounts = [t.amount for t in txs] + ([extra] if extra else [])
    total = sum(amounts, Decimal(0))
    if not amounts:
        return total, None, ""
    if len(amounts) == 1:
        return total, cx.CellWrite("", value=float(total)), num(total) if total > 0 else f"-{num(total)}"
    parts = "".join(("+" if a > 0 else "-") + num(a) for a in amounts)
    if parts.startswith("+"):
        parts = parts[1:]
    return total, cx.CellWrite("", formula=parts), "=" + parts


def writes(plan: Plan) -> dict[str, list[tuple[str, Decimal, cx.CellWrite, str]]]:
    keys = set(plan.columns) | set(plan.extra)
    out: dict[str, list] = defaultdict(list)
    for (month, col) in sorted(keys):
        total, w, shown = cell_for(plan.columns.get((month, col), []), plan.extra.get((month, col)))
        if w is not None:
            w.column = col
            out[month].append((col, total, w, shown))
    return out


# --- commands ----------------------------------------------------------------------

def load_rules(path: Path = RULES_FILE) -> Rules:
    return Rules.model_validate(json.loads(path.read_text(encoding="utf-8")))


def preview(pdfs: list[Path], workbook: Path = WORKBOOK, rules: Rules | None = None) -> tuple[str, Plan]:
    rules = rules or load_rules()
    st = merge([read_pdf(p) for p in pdfs])
    plan = classify(st, rules)
    rows = cx.month_rows(workbook)
    planned = writes(plan)
    lines = [f"# Cashflow {plan.month} — voorstel", "",
             f"Afschrift {st.start:%d-%m-%Y} t/m {st.end:%d-%m-%Y}, {len(st.txs)} posten (totalen gecontroleerd).", ""]
    problems: list[str] = []
    for month, items in sorted(planned.items()):
        exists = month in rows
        if month == plan.month and exists:
            problems.append(f"Maand {month} staat al in de Excel: niets geschreven (dubbel verwerken voorkomen).")
        if month != plan.month and not exists:
            problems.append(f"Maand {month} bestaat nog niet in de Excel.")
        old = cx.current_values(workbook, month) if exists else {}
        lines.append(f"## Rij {month} ({'bestaande rij' if exists else 'nieuwe rij'})")
        for col, total, _w, shown in items:
            note = ""
            if exists and old.get(col) not in (None, 0):
                note = f" — vervangt {old[col]}"
            lines.append(f"- **{col}:** {fmt_eur(total)}  `{shown}`{note}")
        lines.append("")
    lines += ["## Details per kolom"]
    for (month, col), txs in sorted(plan.columns.items()):
        lines.append(f"- {col} ({month}): " + "; ".join(t.label() for t in txs))
    if plan.extra:
        for (month, col), d in plan.extra.items():
            lines.append(f"- {col} ({month}): verschil zorgverzekering {fmt_eur(d)} "
                         f"(premie {fmt_eur(plan.health_premium)}, toeslag {fmt_eur(plan.health_allowance)})")
    lines += ["", "## Weggelaten"] + [f"- {t.label()} — {why}" for t, why in plan.excluded]
    lines += ["", "## Vragen voor Tim"]
    lines += [f"- {t.label()} — {why}" for t, why in plan.flagged] or ["- geen"]
    if problems:
        lines += ["", "## GEWEIGERD"] + [f"- {p}" for p in problems]
    return "\n".join(lines) + "\n", plan


def apply(pdfs: list[Path], workbook: Path = WORKBOOK, rules: Rules | None = None,
          backup_dir: Path = BACKUP_DIR) -> list[Path]:
    text, plan = preview(pdfs, workbook, rules)
    if "## GEWEIGERD" in text:
        raise cx.WorkbookError(text.split("## GEWEIGERD", 1)[1].strip())
    backups = []
    planned = writes(plan)
    # The statement's own month first, so its new row exists before anything else.
    for month in sorted(planned, key=lambda m: (m != plan.month, m)):
        backups.append(cx.write_month(workbook, month, [w for _c, _t, w, _s in planned[month]], backup_dir))
    return backups


def add_rule(column: str, needle: str, path: Path = RULES_FILE) -> None:
    rules = load_rules(path)
    if column in rules.income:
        rules.income[column].append(needle)
    elif column in rules.expense:
        rules.expense[column].append(needle)
    elif column == "expected_incasso":
        rules.expected_incasso.append(needle)
    elif column in ("savings", "health_premium", "health_allowance", "review"):
        getattr(rules, column).append(needle)
    else:
        raise ValueError(f"Unknown column {column}")
    path.write_text(json.dumps(rules.model_dump(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="tools.cashflow")
    sub = p.add_subparsers(dest="cmd", required=True)
    pv = sub.add_parser("preview")
    pv.add_argument("pdfs", nargs="+", type=Path)
    pv.add_argument("--out", type=Path)
    ap = sub.add_parser("apply")
    ap.add_argument("pdfs", nargs="+", type=Path)
    ap.add_argument("--approved", action="store_true")
    ru = sub.add_parser("rule")
    ru.add_argument("column")
    ru.add_argument("needle")
    st = sub.add_parser("set")
    st.add_argument("month")
    st.add_argument("column", choices=cx.INCOME_COLUMNS + cx.EXPENSE_COLUMNS)
    st.add_argument("amount", type=float)
    asx = sub.add_parser("assets")
    asx.add_argument("month")
    for c in cx.ASSET_COLUMNS:
        asx.add_argument(f"--{c.lower()}", type=float)
    a = p.parse_args(argv)
    try:
        if a.cmd == "set":
            if a.month not in cx.month_rows(WORKBOOK):
                raise ValueError(f"Month {a.month} is not in the workbook yet; process its statement first")
            old = cx.current_values(WORKBOOK, a.month).get(a.column)
            b = cx.write_month(WORKBOOK, a.month, [cx.CellWrite(a.column, value=a.amount)], BACKUP_DIR)
            print(f"Backup: {b}\nWritten: {a.month} {a.column} = {a.amount} (was {old})")
        elif a.cmd == "assets":
            values = {c: getattr(a, c.lower()) for c in cx.ASSET_COLUMNS if getattr(a, c.lower()) is not None}
            if not values:
                raise ValueError("Give at least one of --btc --degiro --spaarrekening --rekening --cash")
            b = cx.write_assets(WORKBOOK, a.month, values, BACKUP_DIR)
            print(f"Backup: {b}\nWritten: {WORKBOOK} ({a.month}: {values})")
        elif a.cmd == "preview":
            text, _ = preview(a.pdfs)
            if a.out:
                a.out.parent.mkdir(parents=True, exist_ok=True)
                a.out.write_text(text, encoding="utf-8")
            print(text)
        elif a.cmd == "apply":
            if not a.approved:
                print("REFUSED: apply needs --approved (Tim's OK on the preview).")
                return 2
            for b in apply(a.pdfs):
                print(f"Backup: {b}")
            print(f"Written: {WORKBOOK}")
        else:
            add_rule(a.column, a.needle)
            print(f"Rule added: '{a.needle}' -> {a.column}")
    except (ParseError, cx.WorkbookError, ValueError) as e:
        print(f"REFUSED: {e}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
