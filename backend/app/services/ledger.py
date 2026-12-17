"""Borrower ledger: money lent to a person, repayments, interest and fees.

Kept entirely separate from bank balances. Balances are derived from ledger
entries only. Entries are positive magnitudes; the `kind` sets the direction:
advances, interest and fees increase what is owed, repayments reduce it.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from ..models import BorrowerEntry

INCREASING = {"advance", "interest", "fee"}
DECREASING = {"repayment"}


@dataclass(frozen=True)
class LedgerTotals:
    advanced_cents: int
    repaid_cents: int
    interest_cents: int
    fees_cents: int
    outstanding_cents: int


def totals(entries: Iterable[BorrowerEntry]) -> LedgerTotals:
    buckets = {"advance": 0, "repayment": 0, "interest": 0, "fee": 0}
    for entry in entries:
        if entry.kind not in buckets:
            raise ValueError(f"unknown ledger kind: {entry.kind}")
        if entry.amount_cents <= 0:
            raise ValueError("ledger amounts must be positive")
        buckets[entry.kind] += entry.amount_cents
    outstanding = buckets["advance"] + buckets["interest"] + buckets["fee"] - buckets["repayment"]
    return LedgerTotals(
        advanced_cents=buckets["advance"],
        repaid_cents=buckets["repayment"],
        interest_cents=buckets["interest"],
        fees_cents=buckets["fee"],
        outstanding_cents=outstanding,
    )


def monthly_outstanding(entries: list[BorrowerEntry], today: date) -> list[tuple[str, int]]:
    """Month-end outstanding balance from the first entry month up to `today`."""
    if not entries:
        return []
    ordered = sorted(entries, key=lambda e: (e.entry_date, e.id))
    start = ordered[0].entry_date.replace(day=1)
    series: list[tuple[str, int]] = []
    running = 0
    idx = 0
    year, month = start.year, start.month
    while (year, month) <= (today.year, today.month):
        month_key = f"{year:04d}-{month:02d}"
        while idx < len(ordered) and (ordered[idx].entry_date.year, ordered[idx].entry_date.month) <= (year, month):
            entry = ordered[idx]
            if entry.kind in INCREASING:
                running += entry.amount_cents
            elif entry.kind in DECREASING:
                running -= entry.amount_cents
            idx += 1
        series.append((month_key, running))
        month, year = (1, year + 1) if month == 12 else (month + 1, year)
    return series
