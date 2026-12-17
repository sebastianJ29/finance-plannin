"""Parser for the verified FNB PDF statement layouts supplied by the owner.

The parser intentionally uses the PDF's positioned text rather than a broad
regular expression over the whole document. FNB renders the transaction table
as fixed columns, and the running balance is the strongest integrity check
available for Fusion accounts.
"""

from __future__ import annotations

import io
import re
from collections import defaultdict
from datetime import date

import pdfplumber

from ..money import MoneyParseError, parse_amount_to_cents
from .csv_import import CsvFormatError, ParseResult, ParsedRow

MONTHS = {name: index for index, name in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1)}
_NUMBER = r"\d[\d, ]*\.\d{2}(?:\s*(?:Cr|Dr))?"
_NUMBER_RE = re.compile(rf"{_NUMBER}", re.IGNORECASE)
_DATE_ROW_RE = re.compile(r"^\d{1,2}$")


def parse_fnb_pdf(content: bytes) -> ParseResult:
    try:
        pdf = pdfplumber.open(io.BytesIO(content))
    except Exception as exc:  # pdfplumber exposes several parser exception types
        raise CsvFormatError(f"could not read the PDF statement: {exc}") from exc

    with pdf:
        pages = list(pdf.pages)
        full_text = "\n".join(page.extract_text(x_tolerance=1, y_tolerance=3) or "" for page in pages)
        kind = _statement_kind(full_text)
        if kind is None:
            raise CsvFormatError("the PDF is not a supported FNB Fusion or Private Clients credit-card statement")
        statement_start, statement_end = _statement_dates(full_text, kind)
        opening = _statement_balance(full_text, "Opening Balance")
        closing = _statement_balance(full_text, "Closing Balance")
        if opening is None or closing is None:
            raise CsvFormatError("the FNB statement did not expose opening and closing balances")

        if kind == "fusion":
            rows = _fusion_rows(pages, statement_start, statement_end, opening)
            calculated = opening + sum(row.amount_cents or 0 for row in rows if row.error is None)
            source_format = "fnb_fusion_pdf"
        else:
            rows = _card_rows(pages, statement_end, closing)
            calculated = opening - sum(row.amount_cents or 0 for row in rows if row.error is None)
            source_format = "fnb_credit_card_pdf"

        difference = calculated - closing
        status = "passed" if difference == 0 and not any(row.error for row in rows) else "needs_review"
        return ParseResult(
            rows=rows,
            headers=["Date", "Description", "Amount", "Balance"],
            source_format=source_format,
            statement_start=statement_start,
            statement_end=statement_end,
            opening_balance_cents=opening,
            closing_balance_cents=closing,
            calculated_closing_balance_cents=calculated,
            reconciliation_difference_cents=difference,
            reconciliation_status=status,
        )


def _statement_kind(text: str) -> str | None:
    if "PRIVATE CLIENTS CREDIT CARD" in text or "FNB PREMIER CREDIT" in text:
        return "card"
    if "FNB FUSION" in text and "Transactions in RAND" in text:
        return "fusion"
    return None


def _statement_dates(text: str, kind: str) -> tuple[date, date]:
    period = re.search(
        r"Statement Period\s*:\s*(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})\s+to\s+(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})",
        text,
    )
    if period:
        start = _make_date(period.group(1), period.group(2), period.group(3))
        end = _make_date(period.group(4), period.group(5), period.group(6))
        return start, end

    statement_date = re.search(r"Statement Date\s*:?\s*(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", text)
    if statement_date:
        end = _make_date(statement_date.group(1), statement_date.group(2), statement_date.group(3))
        return end, end
    raise CsvFormatError("the FNB statement date or period could not be read")


def _make_date(day: str, month: str, year: str) -> date:
    month_number = MONTHS.get(month[:3].title())
    if month_number is None:
        raise CsvFormatError(f"unrecognised FNB statement month: {month!r}")
    return date(int(year), month_number, int(day))


def _statement_balance(text: str, label: str) -> int | None:
    match = re.search(rf"{re.escape(label)}\s+({_NUMBER})", text, re.IGNORECASE)
    if not match:
        return None
    raw = match.group(1)
    # Account summary balances without Cr/Dr are positive magnitudes. The
    # transaction importer uses signed movements, not signed balance labels.
    try:
        return abs(parse_amount_to_cents(raw))
    except MoneyParseError as exc:
        raise CsvFormatError(f"could not parse FNB {label.lower()}: {raw!r}") from exc


def _row_groups(page) -> list[list[dict]]:
    words = page.extract_words(x_tolerance=1, y_tolerance=3)
    grouped: defaultdict[float, list[dict]] = defaultdict(list)
    for word in words:
        grouped[round(float(word["top"]), 1)].append(word)
    return [sorted(row, key=lambda word: word["x0"]) for row in grouped.values()]


def _date_from_row(words: list[dict], start: date, end: date) -> date | None:
    day_word = next((word for word in words if word["x0"] < 35 and _DATE_ROW_RE.fullmatch(word["text"])), None)
    month_word = next(
        (word for word in words if word["x0"] < 55 and word["text"][:3].title() in MONTHS),
        None,
    )
    if day_word is None or month_word is None:
        return None
    month = MONTHS[month_word["text"][:3].title()]
    if start == end:
        # Card statements show a single statement date but may include
        # transactions from the previous month, especially around January.
        year = end.year - 1 if month > end.month else end.year
    else:
        year = start.year if month == start.month else end.year
    return date(year, month, int(day_word["text"]))


def _number_in(words: list[dict], left: float, right: float) -> list[str]:
    text = " ".join(word["text"] for word in words if left <= word["x0"] < right)
    return _NUMBER_RE.findall(text)


def _fusion_rows(pages, start: date, end: date, opening: int) -> list[ParsedRow]:
    rows: list[ParsedRow] = []
    previous_balance = opening
    for page in pages:
        for words in _row_groups(page):
            posted_on = _date_from_row(words, start, end)
            amounts = _number_in(words, 430, 500)
            balances = _number_in(words, 500, 550)
            if posted_on is None or not amounts:
                continue
            description = " ".join(word["text"] for word in words if 35 <= word["x0"] < 430).strip()
            amount = _parse_movement(amounts[0])
            error = None
            warning = None
            if not description:
                description = "FNB transaction (description unavailable in PDF text layer)"
                warning = "Verify this row: the PDF did not expose its transaction description."
            if not balances:
                error = error or "running balance was not extractable from the PDF"
            else:
                expected_balance = previous_balance + amount
                actual_balance = _parse_balance(balances[0], expected_balance)
                if actual_balance != expected_balance:
                    error = error or "amount does not reconcile with the statement balance"
                previous_balance = actual_balance
            rows.append(ParsedRow(len(rows) + 1, posted_on, description, amount, error=error, warning=warning))
    return rows


def _card_rows(pages, statement_date: date, closing: int) -> list[ParsedRow]:
    rows: list[ParsedRow] = []
    for page in pages:
        for words in _row_groups(page):
            posted_on = _date_from_row(words, statement_date, statement_date)
            amounts = _number_in(words, 300, 500)
            if posted_on is None or not amounts:
                continue
            description = " ".join(word["text"] for word in words if 59 <= word["x0"] < 325).strip()
            if description.casefold() == "card total":
                continue
            if description.casefold() == "balance transferred" and not (closing == 0 and any(value.casefold().endswith("cr") for value in amounts)):
                continue
            warning = None
            if not description:
                description = "FNB card transaction (description unavailable in PDF text layer)"
                warning = "Verify this row: the PDF did not expose its transaction description."
            rows.append(ParsedRow(len(rows) + 1, posted_on, description, sum(_parse_movement(value) for value in amounts), warning=warning))
    return rows


def _parse_movement(raw: str) -> int:
    try:
        # FNB prints debits as unsigned amounts and credits with a Cr suffix.
        # Normalise the unsigned form to DR before using the shared exact parser.
        normalised = raw.strip()
        if not re.search(r"(?:Cr|Dr)$", normalised, re.IGNORECASE):
            normalised = f"{normalised} DR"
        return parse_amount_to_cents(normalised)
    except MoneyParseError as exc:
        raise CsvFormatError(f"could not parse FNB transaction amount: {raw!r}") from exc


def _parse_balance(raw: str, expected: int | None = None) -> int:
    try:
        if re.search(r"Cr$", raw, re.IGNORECASE):
            return abs(parse_amount_to_cents(raw))
        if re.search(r"Dr$", raw, re.IGNORECASE):
            return -abs(parse_amount_to_cents(raw))
        value = abs(parse_amount_to_cents(raw))
        return -value if expected is not None and expected < 0 else value
    except MoneyParseError as exc:
        raise CsvFormatError(f"could not parse FNB running balance: {raw!r}") from exc
