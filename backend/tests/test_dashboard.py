from .conftest import make_account, upload


def test_monthly_figures_use_latest_month_with_activity(client):
    account = make_account(client, opening_balance="0")
    preview = upload(
        client,
        account["id"],
        "m.csv",
        b"Date,Description,Amount\n2026-10-01,SALARY ACME,20000.00\n2026-10-03,GROCERIES,-500.00\n2026-10-04,INTEREST CHARGED,-12.50\n",
    ).json()
    client.post(f"/api/imports/{preview['id']}/commit", json={"skip_rows": []})

    dash = client.get("/api/dashboard").json()
    assert dash["month"]["year"] == 2026 and dash["month"]["month"] == 10
    assert dash["month"]["income_cents"] == 2000000
    assert dash["month"]["spending_cents"] == 50000 + 1250
    assert dash["interest_paid_cents"] == 1250
    assert dash["available_cash_cents"] == 2000000 - 50000 - 1250


def test_empty_database_reports_empty_state(client):
    dash = client.get("/api/dashboard").json()
    assert dash["empty"] is True
    assert dash["available_cash_cents"] == 0
