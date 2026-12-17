"""Dashboard and spending analytics. Deterministic, computed from stored transactions."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import ASSET_KINDS, LIABILITY_KINDS, Account, Borrower, Transaction
from .balances import account_balance_cents
from .ledger import totals as ledger_totals

# Categories that are real money movements but are not salary, income or spending.
NON_INCOME_CATEGORIES = {"Loan disbursement", "Lending repayment", "Transfer"}
NON_SPEND_CATEGORIES = {"Lending", "Loan disbursement", "Transfer", "Credit card payment"}
INTEREST_CATEGORY = "Interest"
FEE_CATEGORY = "Bank fees"


def _month_bounds(year: int, month: int) -> tuple[date, date]:
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, end


def _analysable(stmt):
    return stmt.where(Transaction.is_transfer.is_(False), Transaction.excluded.is_(False))


@dataclass
class MonthFlow:
    month: str
    income_cents: int
    spending_cents: int


def monthly_flow(session: Session, year: int, month: int) -> tuple[int, int]:
    start, end = _month_bounds(year, month)
    rows = session.scalars(
        _analysable(select(Transaction)).where(Transaction.posted_on >= start, Transaction.posted_on < end)
    ).all()
    income = sum(t.amount_cents for t in rows if t.amount_cents > 0 and t.category not in NON_INCOME_CATEGORIES)
    spending = -sum(t.amount_cents for t in rows if t.amount_cents < 0 and t.category not in NON_SPEND_CATEGORIES)
    return income, spending


def cash_flow_series(session: Session, today: date, months: int = 6) -> list[MonthFlow]:
    series: list[MonthFlow] = []
    year, month = today.year, today.month
    keys: list[tuple[int, int]] = []
    for _ in range(months):
        keys.append((year, month))
        month, year = (12, year - 1) if month == 1 else (month - 1, year)
    for year, month in reversed(keys):
        income, spending = monthly_flow(session, year, month)
        series.append(MonthFlow(f"{year:04d}-{month:02d}", income, spending))
    return series


def spending_by_category(session: Session, year: int, month: int) -> list[tuple[str, int]]:
    start, end = _month_bounds(year, month)
    rows = session.scalars(
        _analysable(select(Transaction)).where(
            Transaction.posted_on >= start, Transaction.posted_on < end, Transaction.amount_cents < 0
        )
    ).all()
    buckets: dict[str, int] = defaultdict(int)
    for t in rows:
        label = t.category or "Uncategorised"
        if label in NON_SPEND_CATEGORIES:
            continue
        buckets[label] += -t.amount_cents
    return sorted(buckets.items(), key=lambda kv: kv[1], reverse=True)


def category_total(session: Session, category: str) -> int:
    rows = session.scalars(select(Transaction).where(Transaction.category == category)).all()
    return -sum(t.amount_cents for t in rows if t.amount_cents < 0)


def focus_month(session: Session, today: date) -> tuple[int, int]:
    """The month the monthly figures describe: the latest month with activity, else the current month."""
    latest = session.scalar(select(func.max(Transaction.posted_on)))
    if latest is None:
        return today.year, today.month
    return latest.year, latest.month


def dashboard(session: Session, today: date) -> dict:
    accounts = session.scalars(select(Account).order_by(Account.id)).all()
    year, month = focus_month(session, today)
    available = 0
    debt = 0
    liabilities = []
    for account in accounts:
        balance = account_balance_cents(session, account)
        if account.kind in ASSET_KINDS:
            available += balance
        elif account.kind in LIABILITY_KINDS:
            debt += balance
            liabilities.append(
                {
                    "id": account.id,
                    "name": account.name,
                    "kind": account.kind,
                    "owed_cents": balance,
                    "interest_rate_bps": account.interest_rate_bps,
                    "credit_limit_cents": account.credit_limit_cents,
                }
            )

    borrowers = session.scalars(select(Borrower)).all()
    owed_to_me = sum(ledger_totals(b.entries).outstanding_cents for b in borrowers)

    income, spending = monthly_flow(session, year, month)
    breakdown = spending_by_category(session, year, month)
    uncategorised_credits = _uncategorised_credit_count(session, year, month)
    interest_paid = category_total(session, INTEREST_CATEGORY)
    bank_fees = category_total(session, FEE_CATEGORY)

    recent = session.scalars(select(Transaction).order_by(Transaction.posted_on.desc(), Transaction.id.desc()).limit(8)).all()
    return {
        "as_of": today.isoformat(),
        "available_cash_cents": available,
        "total_debt_cents": debt,
        "owed_to_me_cents": owed_to_me,
        "interest_paid_cents": interest_paid,
        "bank_fees_cents": bank_fees,
        "month": {"year": year, "month": month, "income_cents": income, "spending_cents": spending},
        "cash_flow": [
            {"month": m.month, "income_cents": m.income_cents, "spending_cents": m.spending_cents}
            for m in cash_flow_series(session, today)
        ],
        "spending_breakdown": [{"category": c, "amount_cents": a} for c, a in breakdown],
        "liabilities": liabilities,
        "recent_transactions": [
            {
                "id": t.id,
                "account_id": t.account_id,
                "posted_on": t.posted_on.isoformat(),
                "description": t.description,
                "amount_cents": t.amount_cents,
                "category": t.category,
                "is_transfer": t.is_transfer,
            }
            for t in recent
        ],
        "uncategorised_credits": uncategorised_credits,
        "insights": _insights(breakdown, income, spending, interest_paid, bank_fees, uncategorised_credits),
        "empty": len(accounts) == 0,
    }


def _uncategorised_credit_count(session: Session, year: int, month: int) -> int:
    start, end = _month_bounds(year, month)
    return len(
        session.scalars(
            _analysable(select(Transaction.id)).where(
                Transaction.posted_on >= start,
                Transaction.posted_on < end,
                Transaction.amount_cents > 0,
                Transaction.category.is_(None),
            )
        ).all()
    )


def _insights(breakdown, income, spending, interest_paid, bank_fees, uncategorised_credits: int) -> list[str]:
    notes: list[str] = []
    if uncategorised_credits:
        notes.append(
            f"{uncategorised_credits} incoming payment{'s' if uncategorised_credits != 1 else ''} this month "
            "has no category. Check whether any are repayments from borrowers, which are not income."
        )
    named = [(c, a) for c, a in breakdown if c != "Uncategorised"]
    if spending and named:
        top_label, top_amount = named[0]
        share = round(top_amount * 100 / spending)
        notes.append(f"{top_label} is the largest named spending category this month at {share}% of outgoings.")
    if income and spending:
        notes.append(f"Spending is {round(spending * 100 / income)}% of income recorded this month.")
    if interest_paid:
        notes.append("Interest charges are recorded on your accounts. Reviewing rates may reduce them.")
    if bank_fees:
        notes.append("Bank fees are being tracked. Check the fee category for avoidable charges.")
    return notes
