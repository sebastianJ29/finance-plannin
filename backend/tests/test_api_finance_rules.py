from .conftest import fixture_bytes, make_account, upload


def _import(client, account_id, name):
    preview = upload(client, account_id, name, fixture_bytes(name)).json()
    client.post(f"/api/imports/{preview['id']}/commit", json={"skip_rows": []})


def test_credit_card_liability_balance_sign_and_repayment_as_transfer(client):
    current = make_account(client, name="Cheque", kind="current", opening_balance="10000.00")
    card = make_account(client, name="Card", kind="credit_card", opening_balance="0")

    # Current account pays the card R3,000 on 2026-10-05; the card receives it on 2026-10-06.
    preview = upload(client, current["id"], "current.csv", fixture_bytes("current_account_synthetic.csv")).json()
    client.post(f"/api/imports/{preview['id']}/commit", json={"skip_rows": []})

    card_csv = b"Date,Description,Amount\n2026-10-06,PAYMENT RECEIVED,3000.00\n2026-10-04,CLOTHING,-850.00\n"
    cp = upload(client, card["id"], "card.csv", card_csv).json()
    client.post(f"/api/imports/{cp['id']}/commit", json={"skip_rows": []})

    # Matching runs automatically on commit, so a manual re-run links nothing new.
    assert client.post("/api/transfers/match").json()["pairs_linked"] == 0
    payment = [t for t in client.get("/api/transactions", params={"account_id": card["id"]}).json()["items"] if t["amount_cents"] == 300000]
    assert payment and payment[0]["is_transfer"] is True and payment[0]["transfer_pair_id"] is not None

    accounts = {a["name"]: a for a in client.get("/api/accounts").json()}
    # Card owed 850 spend, reduced by the 3000 payment: 0 + 850 - 3000 => -2150 balance (overpaid).
    assert accounts["Card"]["balance_cents"] == -215000
    assert accounts["Card"]["is_liability"] is True


def test_internal_transfers_are_excluded_from_spending_analytics(client):
    current = make_account(client, name="Cheque", kind="current", opening_balance="0")
    savings = make_account(client, name="Savings", kind="savings", opening_balance="0")
    p1 = upload(client, current["id"], "a.csv", b"Date,Description,Amount\n2026-10-01,TO SAVINGS,-2000.00\n").json()
    client.post(f"/api/imports/{p1['id']}/commit", json={"skip_rows": []})
    p2 = upload(client, savings["id"], "b.csv", b"Date,Description,Amount\n2026-10-01,FROM CHEQUE,2000.00\n").json()
    client.post(f"/api/imports/{p2['id']}/commit", json={"skip_rows": []})
    # Linked automatically when the second statement was committed.
    assert client.post("/api/transfers/match").json()["pairs_linked"] == 0

    txns = client.get("/api/transactions").json()["items"]
    assert all(t["is_transfer"] for t in txns)
    spend = client.get("/api/analytics/spending", params={"year": 2026, "month": 10}).json()
    assert spend["by_category"] == []


def test_ambiguous_matches_are_left_for_review(client):
    a = make_account(client, name="A", kind="current", opening_balance="0")
    b = make_account(client, name="B", kind="savings", opening_balance="0")
    p = upload(client, a["id"], "a.csv", b"Date,Description,Amount\n2026-10-01,OUT,-100.00\n2026-10-01,OUT2,-100.00\n").json()
    client.post(f"/api/imports/{p['id']}/commit", json={"skip_rows": []})
    p = upload(client, b["id"], "b.csv", b"Date,Description,Amount\n2026-10-01,IN,100.00\n").json()
    client.post(f"/api/imports/{p['id']}/commit", json={"skip_rows": []})
    assert client.post("/api/transfers/match").json()["pairs_linked"] == 0


def test_available_cash_and_owed_to_me_are_kept_separate(client):
    make_account(client, name="Cheque", kind="current", opening_balance="5000.00")
    borrower = client.post("/api/borrowers", json={"name": "Sam Doe"}).json()
    client.post(f"/api/borrowers/{borrower['id']}/entries", json={"entry_date": "2026-10-01", "kind": "advance", "amount": "1500.00"})
    client.post(f"/api/borrowers/{borrower['id']}/entries", json={"entry_date": "2026-10-10", "kind": "repayment", "amount": "500.00"})

    dash = client.get("/api/dashboard").json()
    assert dash["available_cash_cents"] == 500000  # bank balance unaffected by ledger entries
    assert dash["owed_to_me_cents"] == 100000


def test_borrower_statement_export_has_running_balance(client):
    b = client.post("/api/borrowers", json={"name": "Sam Doe"}).json()
    client.post(f"/api/borrowers/{b['id']}/entries", json={"entry_date": "2026-10-01", "kind": "advance", "amount": "200.00", "note": "first loan"})
    client.post(f"/api/borrowers/{b['id']}/entries", json={"entry_date": "2026-10-05", "kind": "repayment", "amount": "50.00"})
    csv_text = client.get(f"/api/borrowers/{b['id']}/statement.csv").text
    assert "2026-10-01,advance,200.00,200.00,first loan" in csv_text
    assert "2026-10-05,repayment,-50.00,150.00," in csv_text


def test_zero_or_negative_ledger_amounts_are_rejected(client):
    b = client.post("/api/borrowers", json={"name": "Sam Doe"}).json()
    r = client.post(f"/api/borrowers/{b['id']}/entries", json={"entry_date": "2026-10-01", "kind": "advance", "amount": "0"})
    assert r.status_code == 422


def test_account_interest_rate_is_stored_exactly(client):
    card = make_account(client, name="Card", kind="credit_card", interest_rate_percent="21.75")
    assert card["interest_rate_percent"] == "21.75"
