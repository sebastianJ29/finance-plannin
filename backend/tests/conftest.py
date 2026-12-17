from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture()
def client(tmp_path):
    settings = Settings(data_dir=tmp_path / "data")
    app = create_app(settings)
    with TestClient(app) as c:
        yield c


def make_account(client, **overrides):
    body = {"name": "Test current", "kind": "current", "opening_balance": "0"}
    body.update(overrides)
    r = client.post("/api/accounts", json=body)
    assert r.status_code == 201, r.text
    return r.json()


def upload(client, account_id, filename, content: bytes):
    return client.post("/api/imports", data={"account_id": str(account_id)}, files={"file": (filename, content, "text/csv")})


def fixture_bytes(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()
