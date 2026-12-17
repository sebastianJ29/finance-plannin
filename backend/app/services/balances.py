"""Account balances and debt, computed exactly from integer cents."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import ASSET_KINDS, LIABILITY_KINDS, Account, Transaction


def account_movement_cents(session: Session, account: Account) -> int:
    """Sum of all transactions on or after the account's opening-balance date."""
    stmt = select(func.coalesce(func.sum(Transaction.amount_cents), 0)).where(Transaction.account_id == account.id)
    if account.opening_balance_date is not None:
        stmt = stmt.where(Transaction.posted_on >= account.opening_balance_date)
    return int(session.scalar(stmt) or 0)


def account_balance_cents(session: Session, account: Account) -> int:
    """Asset: money held. Liability: money owed (always reported as a positive amount).

    Money out (negative amounts) increases what a liability holder owes, and
    money in (positive amounts, such as a repayment) reduces it.
    """
    movement = account_movement_cents(session, account)
    if account.kind in ASSET_KINDS:
        return account.opening_balance_cents + movement
    if account.kind in LIABILITY_KINDS:
        return account.opening_balance_cents - movement
    raise ValueError(f"unknown account kind: {account.kind}")


def is_liability(account: Account) -> bool:
    return account.kind in LIABILITY_KINDS

