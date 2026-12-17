import pytest

from app.money import MoneyParseError, format_zar, parse_amount_to_cents


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("1,234.56", 123456),
        ("-1234.56", -123456),
        ("(12.50)", -1250),
        ("12.50DR", -1250),
        ("12.50 CR", 1250),
        ("R 1 000", 100000),
        ("0.1", 10),
        ("+7", 700),
    ],
)
def test_parses_bank_style_amounts_to_integer_cents(raw, expected):
    assert parse_amount_to_cents(raw) == expected


@pytest.mark.parametrize("raw", ["", "abc", "12.345", "1.2.3", "1e5", "NaN"])
def test_rejects_ambiguous_or_invalid_amounts(raw):
    with pytest.raises(MoneyParseError):
        parse_amount_to_cents(raw)


def test_no_floating_point_drift_on_repeated_addition():
    total = 0
    for _ in range(1000):
        total += parse_amount_to_cents("0.10")
    assert total == 10000


def test_format_zar_groups_thousands():
    assert format_zar(123456789) == "R 1 234 567.89"
    assert format_zar(-5000) == "-R 50.00"
