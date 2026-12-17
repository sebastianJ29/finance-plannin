from datetime import date

from app.services.csv_import import ParseResult, ParsedRow

from .conftest import fixture_bytes, make_account, upload


def test_preview_then_commit_persists_transactions_and_is_idempotent(client):
    account = make_account(client, name="Cheque", kind="current", opening_balance="1000.00")
    r = upload(client, account["id"], "statement.csv", fixture_bytes("current_account_synthetic.csv"))
    assert r.status_code == 201, r.text
    preview = r.json()
    assert preview["status"] == "pending"
    assert preview["imported_count"] == 0  # nothing saved until confirmed
    assert client.get("/api/transactions").json()["total"] == 0

    commit = client.post(f"/api/imports/{preview['id']}/commit", json={"skip_rows": []})
    assert commit.status_code == 200, commit.text
    assert commit.json()["status"] == "committed"
    assert commit.json()["imported_count"] == 9

    listing = client.get("/api/transactions", params={"q": "COFFEE"}).json()
    assert listing["total"] == 2  # two identical same-day rows both kept

    again = upload(client, account["id"], "statement.csv", fixture_bytes("current_account_synthetic.csv"))
    assert again.status_code == 422
    assert "already imported" in again.json()["detail"]


def test_overlapping_different_file_skips_known_rows_as_duplicates(client):
    account = make_account(client)
    first = upload(client, account["id"], "a.csv", fixture_bytes("current_account_synthetic.csv")).json()
    client.post(f"/api/imports/{first['id']}/commit", json={"skip_rows": []})

    overlap = b"Date,Description,Amount\n2026-10-02,WOOLWORTHS SANDTON,-512.40\n2026-11-01,NEW SHOP,-10.00\n"
    second = upload(client, account["id"], "b.csv", overlap).json()
    assert second["duplicate_count"] == 1
    committed = client.post(f"/api/imports/{second['id']}/commit", json={"skip_rows": []}).json()
    assert committed["imported_count"] == 1
    assert committed["duplicate_count"] == 1


def test_skipped_rows_are_not_imported(client):
    account = make_account(client)
    preview = upload(client, account["id"], "s.csv", fixture_bytes("current_account_synthetic.csv")).json()
    committed = client.post(f"/api/imports/{preview['id']}/commit", json={"skip_rows": [2, 3]}).json()
    assert committed["imported_count"] == 7


def test_original_values_survive_user_corrections(client):
    account = make_account(client)
    preview = upload(client, account["id"], "s.csv", fixture_bytes("current_account_synthetic.csv")).json()
    client.post(f"/api/imports/{preview['id']}/commit", json={"skip_rows": []})
    txn = client.get("/api/transactions", params={"q": "WOOLWORTHS"}).json()["items"][0]

    updated = client.patch(
        f"/api/transactions/{txn['id']}",
        json={"description": "Groceries", "category": "Groceries", "merchant": "Woolworths"},
    ).json()
    assert updated["description"] == "Groceries"
    assert updated["original"]["description"] == "WOOLWORTHS SANDTON"
    assert updated["original"]["amount_cents"] == -51240
    assert updated["amount_cents"] == -51240


def test_bad_rows_are_reported_in_preview(client):
    account = make_account(client, name="Card", kind="credit_card")
    preview = upload(client, account["id"], "card.csv", fixture_bytes("credit_card_synthetic.csv")).json()
    errors = [r for r in preview["rows"] if r["error"]]
    assert len(errors) == 1
    assert "unrecognised amount" in errors[0]["error"]


def test_fnb_preview_retains_source_format_and_reconciliation(client, monkeypatch):
    account = make_account(client, name="FNB", kind="current")

    def fake_parse(_filename, _content):
        return ParseResult(
            rows=[ParsedRow(1, date(2026, 4, 1), "Synthetic FNB row", -100, warning="verify")],
            source_format="fnb_fusion_pdf",
            statement_start=date(2026, 3, 2),
            statement_end=date(2026, 4, 1),
            opening_balance_cents=1_000,
            closing_balance_cents=900,
            calculated_closing_balance_cents=900,
            reconciliation_difference_cents=0,
            reconciliation_status="passed",
        )

    monkeypatch.setattr("app.services.imports._parse_statement", fake_parse)
    response = upload(client, account["id"], "statement.pdf", b"synthetic PDF")

    assert response.status_code == 201, response.text
    preview = response.json()
    assert preview["source_format"] == "fnb_fusion_pdf"
    assert preview["reconciliation"]["status"] == "passed"
    assert preview["rows"][0]["warning"] == "verify"
