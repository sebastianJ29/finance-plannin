from datetime import date
from pathlib import Path

import pytest

from app.services.csv_import import CsvFormatError, parse_csv

FIXTURES = Path(__file__).parent / "fixtures"


def test_single_signed_amount_column():
    result = parse_csv((FIXTURES / "current_account_synthetic.csv").read_bytes())
    assert len(result.rows) == 9
    assert all(r.error is None for r in result.rows)
    first = result.rows[0]
    assert first.posted_on == date(2026, 10, 1)
    assert first.amount_cents == 2500000
    assert result.rows[1].amount_cents == -51240


def test_debit_and_credit_columns_and_bad_rows_are_reported_not_guessed():
    result = parse_csv((FIXTURES / "credit_card_synthetic.csv").read_bytes())
    clothing, petrol, payment, bad = result.rows
    assert clothing.amount_cents == -85000
    assert petrol.amount_cents == -64025
    assert payment.amount_cents == 300000
    assert bad.error is not None
    assert bad.amount_cents is None


def test_rejects_files_without_recognisable_headers():
    with pytest.raises(CsvFormatError):
        parse_csv((FIXTURES / "bad_headers_synthetic.csv").read_bytes())


def test_rejects_empty_file():
    with pytest.raises(CsvFormatError):
        parse_csv(b"")


@pytest.mark.parametrize("value, expected", [("2026-10-01", date(2026, 10, 1)), ("01/10/2026", date(2026, 10, 1)), ("1 Oct 2026", date(2026, 10, 1))])
def test_date_formats(value, expected):
    from app.services.csv_import import parse_date

    assert parse_date(value) == expected
