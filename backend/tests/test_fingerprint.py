from datetime import date

from app.services.fingerprint import RawRow, assign_fingerprints, fingerprint


def test_identical_rows_in_one_file_get_distinct_fingerprints():
    rows = [
        RawRow(2, date(2026, 10, 3), "COFFEE SHOP", -4500),
        RawRow(3, date(2026, 10, 3), "COFFEE SHOP", -4500),
    ]
    fps = [fp for _, fp in assign_fingerprints(1, rows)]
    assert fps[0] != fps[1]


def test_overlapping_statements_produce_matching_fingerprints():
    first = assign_fingerprints(1, [RawRow(2, date(2026, 10, 3), "COFFEE SHOP", -4500)])
    second = assign_fingerprints(1, [RawRow(9, date(2026, 10, 3), "  coffee   shop ", -4500)])
    assert first[0][1] == second[0][1]


def test_different_account_gives_different_fingerprint():
    assert fingerprint(1, date(2026, 10, 3), -4500, "COFFEE", 0) != fingerprint(2, date(2026, 10, 3), -4500, "COFFEE", 0)
