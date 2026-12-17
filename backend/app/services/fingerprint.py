"""Deterministic duplicate fingerprints.

A transaction's fingerprint is a hash over its account, date, signed amount,
normalised description and its occurrence index within the file. The
occurrence index lets two identical purchases on the same day both survive,
while re-importing an overlapping statement still matches the existing rows.
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

_WS_RE = re.compile(r"\s+")


def normalise_description(text: str) -> str:
    return _WS_RE.sub(" ", text or "").strip().upper()


def fingerprint(account_id: int, posted_on: date, amount_cents: int, description: str, occurrence: int) -> str:
    payload = "|".join(
        [str(account_id), posted_on.isoformat(), str(amount_cents), normalise_description(description), str(occurrence)]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class RawRow:
    row_number: int
    posted_on: date
    description: str
    amount_cents: int


def assign_fingerprints(account_id: int, rows: Iterable[RawRow]) -> list[tuple[RawRow, str]]:
    """Return each row with its fingerprint, numbering identical rows in file order."""
    seen: Counter[tuple[date, int, str]] = Counter()
    out: list[tuple[RawRow, str]] = []
    for row in rows:
        key = (row.posted_on, row.amount_cents, normalise_description(row.description))
        occurrence = seen[key]
        seen[key] += 1
        out.append((row, fingerprint(account_id, row.posted_on, row.amount_cents, row.description, occurrence)))
    return out

