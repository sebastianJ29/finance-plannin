"""Generic CSV statement parser.

This is the reliable fallback importer. It does not claim to understand any
specific bank's layout. It detects common header names, supports a single
signed amount column or separate debit and credit columns, and reports every
row it could not parse rather than guessing.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import date, datetime

from ..money import MoneyParseError, parse_amount_to_cents

DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%d %b %Y", "%d %B %Y")

DATE_HEADERS = ("date", "transaction date", "posting date", "posted", "posted date", "value date")
DESC_HEADERS = ("description", "details", "narrative", "transaction description", "memo", "reference", "payee")
AMOUNT_HEADERS = ("amount", "transaction amount", "amount (zar)", "amount zar")
DEBIT_HEADERS = ("debit", "debit amount", "withdrawal", "withdrawals", "money out", "paid out")
CREDIT_HEADERS = ("credit", "credit amount", "deposit", "deposits", "money in", "paid in")


class CsvFormatError(ValueError):
    pass


@dataclass
class ParsedRow:
    row_number: int
    posted_on: date | None
    description: str
    amount_cents: int | None
    error: str | None = None
    warning: str | None = None


@dataclass
class ParseResult:
    rows: list[ParsedRow] = field(default_factory=list)
    headers: list[str] = field(default_factory=list)
    source_format: str = "generic_csv"
    statement_start: date | None = None
    statement_end: date | None = None
    opening_balance_cents: int | None = None
    closing_balance_cents: int | None = None
    calculated_closing_balance_cents: int | None = None
    reconciliation_difference_cents: int | None = None
    reconciliation_status: str | None = None


def parse_date(raw: str) -> date:
    text = (raw or "").strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"unrecognised date: {raw!r}")


def _find(headers: list[str], candidates: tuple[str, ...]) -> int | None:
    for candidate in candidates:
        if candidate in headers:
            return headers.index(candidate)
    return None


def parse_csv(content: bytes) -> ParseResult:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("cp1252")

    reader = csv.reader(io.StringIO(text))
    try:
        raw_headers = next(reader)
    except StopIteration as exc:
        raise CsvFormatError("the file is empty") from exc

    headers = [h.strip().lower() for h in raw_headers]
    date_idx = _find(headers, DATE_HEADERS)
    desc_idx = _find(headers, DESC_HEADERS)
    amount_idx = _find(headers, AMOUNT_HEADERS)
    debit_idx = _find(headers, DEBIT_HEADERS)
    credit_idx = _find(headers, CREDIT_HEADERS)

    if date_idx is None or desc_idx is None:
        raise CsvFormatError("could not find a date and a description column in the header row")
    if amount_idx is None and debit_idx is None and credit_idx is None:
        raise CsvFormatError("could not find an amount, debit or credit column in the header row")

    result = ParseResult(headers=raw_headers)
    for row_number, row in enumerate(reader, start=2):
        if not any(cell.strip() for cell in row):
            continue
        parsed = ParsedRow(row_number=row_number, posted_on=None, description="", amount_cents=None)
        try:
            parsed.posted_on = parse_date(row[date_idx])
            parsed.description = row[desc_idx].strip()
            if not parsed.description:
                raise ValueError("empty description")
            parsed.amount_cents = _row_amount(row, amount_idx, debit_idx, credit_idx)
        except (ValueError, IndexError, MoneyParseError) as exc:
            parsed.error = str(exc)
        result.rows.append(parsed)
    return result


def _row_amount(row: list[str], amount_idx, debit_idx, credit_idx) -> int:
    if amount_idx is not None and row[amount_idx].strip():
        return parse_amount_to_cents(row[amount_idx])

    credit = row[credit_idx].strip() if credit_idx is not None and credit_idx < len(row) else ""
    debit = row[debit_idx].strip() if debit_idx is not None and debit_idx < len(row) else ""
    if credit and debit:
        raise MoneyParseError("both debit and credit are filled in")
    if credit:
        return abs(parse_amount_to_cents(credit))
    if debit:
        return -abs(parse_amount_to_cents(debit))
    raise MoneyParseError("no amount on this row")
