from .conftest import make_account, upload


def test_uncategorised_incoming_payments_are_flagged_not_counted_silently(client):
    account = make_account(client, opening_balance="0")
    preview = upload(
        client,
        account["id"],
        "i.csv",
        b"Date,Description,Amount\n2026-10-01,SALARY ACME,20000.00\n2026-10-15,PAYMENT FROM SAM DOE,800.00\n",
    ).json()
    client.post(f"/api/imports/{preview['id']}/commit", json={"skip_rows": []})
    dash = client.get("/api/dashboard").json()
    assert dash["uncategorised_credits"] == 1
    assert any("no category" in note for note in dash["insights"])
