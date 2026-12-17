from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_spa_fallback_cannot_read_outside_frontend_dist(tmp_path, monkeypatch):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html>FLOWSTATE</html>")
    secret = tmp_path / "secret.txt"
    secret.write_text("do not disclose")
    monkeypatch.setattr("app.main.FRONTEND_DIST", dist)

    app = create_app(Settings(data_dir=tmp_path / "data"))
    with TestClient(app) as client:
        response = client.get("/%2e%2e/secret.txt")

    assert response.status_code == 404


def test_mutating_request_from_foreign_origin_is_rejected(client):
    response = client.post(
        "/api/accounts",
        headers={"Origin": "https://evil.example"},
        json={"name": "Should not exist", "kind": "current", "opening_balance": "0"},
    )

    assert response.status_code == 403
    assert client.get("/api/accounts").json() == []


def test_mutating_request_from_local_frontend_origin_is_allowed(client):
    response = client.post(
        "/api/accounts",
        headers={"Origin": "http://127.0.0.1:5173"},
        json={"name": "Local account", "kind": "current", "opening_balance": "0"},
    )

    assert response.status_code == 201
