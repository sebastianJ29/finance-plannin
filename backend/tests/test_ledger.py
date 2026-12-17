from datetime import date
from types import SimpleNamespace

from app.services.ledger import monthly_outstanding, totals


def e(kind, amount, when):
    return SimpleNamespace(kind=kind, amount_cents=amount, entry_date=when, id=hash((kind, amount, when)) & 0xFFFF)


def test_advances_interest_and_fees_increase_repayments_decrease():
    entries = [
        e("advance", 150000, date(2026, 10, 12)),
        e("interest", 1250, date(2026, 10, 31)),
        e("fee", 6900, date(2026, 10, 31)),
        e("repayment", 80000, date(2026, 10, 15)),
    ]
    t = totals(entries)
    assert t.advanced_cents == 150000
    assert t.repaid_cents == 80000
    assert t.outstanding_cents == 150000 + 1250 + 6900 - 80000


def test_repayment_never_drives_balance_below_recorded_entries_silently():
    # Overpayment is shown as a negative outstanding balance: it is visible, not hidden.
    entries = [e("advance", 1000, date(2026, 1, 1)), e("repayment", 1500, date(2026, 1, 2))]
    assert totals(entries).outstanding_cents == -500


def test_monthly_outstanding_is_cumulative_and_covers_gap_months():
    entries = [
        e("advance", 100000, date(2026, 10, 1)),
        e("repayment", 20000, date(2026, 12, 1)),
    ]
    series = dict(monthly_outstanding(entries, date(2026, 12, 17)))
    assert series == {"2026-10": 100000, "2026-11": 100000, "2026-12": 80000}


def test_no_entries_gives_no_series():
    assert monthly_outstanding([], date(2026, 12, 17)) == []
