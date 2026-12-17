"""Exact money handling.

All authoritative amounts are stored as integer cents (ZAR minor units).
Floats are never used. Decimal is used only at parsing and display edges.
"""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
_AMOUNT_RE = re.compile(r"^[+-]?\d+(\.\d{1,2})?$")


class MoneyParseError(ValueError):
    pass


def parse_amount_to_cents(raw: str) -> int:
    """Parse a bank-style amount string into signed integer cents.

    Accepted forms: 1,234.56   -1234.56   (1234.56)   1234.56 CR   1234.56 DR   R 1,234.56
    Money in is positive and money out is negative. A DR suffix means debit (negative);
    a CR suffix means credit (positive). Comma-decimal input such as "1 234,56" is
    rejected, because the separator is ambiguous; callers must normalise it first.
    """
    if raw is None:
        raise MoneyParseError("missing amount")
    text = str(raw).strip().upper()
    if not text:
        raise MoneyParseError("empty amount")

    sign = 1
    # Read the suffix before removing currency symbols, so the R in CR/DR is not stripped.
    if text.endswith("DR"):
        sign, text = -1, text[:-2].strip()
    elif text.endswith("CR"):
        sign, text = 1, text[:-2].strip()

    for prefix in ("ZAR", "R"):
        if text.startswith(prefix):
            text = text[len(prefix):].strip()
            break

    if text.startswith("(") and text.endswith(")"):
        sign, text = -sign, text[1:-1].strip()

    text = text.replace(" ", "").replace(",", "")
    if not _AMOUNT_RE.match(text):
        raise MoneyParseError(f"unrecognised amount: {raw!r}")
    value = Decimal(text) * sign
    return int((value * 100).to_integral_value(rounding=ROUND_HALF_UP))


def cents_to_decimal(cents: int) -> Decimal:
    return (Decimal(cents) / 100).quantize(CENT)


def format_zar(cents: int) -> str:
    value = cents_to_decimal(abs(cents))
    sign = "-" if cents < 0 else ""
    whole, frac = f"{value:.2f}".split(".")
    groups = []
    while len(whole) > 3:
        groups.insert(0, whole[-3:])
        whole = whole[:-3]
    groups.insert(0, whole)
    return f"{sign}R {' '.join(groups)}.{frac}"
