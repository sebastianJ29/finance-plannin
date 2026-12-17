"""Internal transfer matching.

A transfer is a movement between two of the user's own accounts: equal and
opposite amounts, posted within a few days. Matching is deliberately
conservative. A pair is only linked when there is exactly one candidate on
each side, so ambiguous movements stay unmatched for manual review rather
than being silently excluded from income and spending.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Transaction

MAX_DAY_GAP = 3


def match_transfers(session: Session) -> int:
    """Link unambiguous internal transfers. Returns the number of pairs created."""
    open_rows = list(
        session.scalars(
            select(Transaction)
            .where(Transaction.is_transfer.is_(False), Transaction.transfer_pair_id.is_(None))
            .order_by(Transaction.posted_on, Transaction.id)
        )
    )
    by_amount: dict[int, list[Transaction]] = defaultdict(list)
    for txn in open_rows:
        by_amount[txn.amount_cents].append(txn)

    def candidates(txn: Transaction) -> list[Transaction]:
        out = []
        for other in by_amount.get(-txn.amount_cents, []):
            if other.account_id == txn.account_id:
                continue
            if other.is_transfer or other.transfer_pair_id is not None:
                continue
            if abs((other.posted_on - txn.posted_on).days) <= MAX_DAY_GAP:
                out.append(other)
        return out

    pairs = 0
    claimed: set[int] = set()
    for txn in open_rows:
        if txn.id in claimed or txn.amount_cents == 0:
            continue
        options = [c for c in candidates(txn) if c.id not in claimed]
        if len(options) != 1:
            continue
        partner = options[0]
        reverse = [c for c in candidates(partner) if c.id not in claimed]
        if len(reverse) != 1 or reverse[0].id != txn.id:
            continue
        txn.is_transfer = True
        partner.is_transfer = True
        txn.transfer_pair_id = partner.id
        partner.transfer_pair_id = txn.id
        claimed.update({txn.id, partner.id})
        pairs += 1
    session.flush()
    return pairs
