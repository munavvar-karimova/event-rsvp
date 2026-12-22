import pytest

from rsvp import create_user
from rsvp.db import connect


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": ""}, {"X-API-Key": "wrong"}])
@pytest.mark.parametrize("method, path", [("GET", "/v1/events"), ("GET", "/v1/events/1")])
def test_valid_key_is_required(client, headers, method, path):
    response = client.request(method, path, headers=headers)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_event_is_not_created_without_key(client, login, event_body):
    assert client.post("/v1/events", json=event_body).status_code == 401
    assert login("leyla").get("/v1/events").json()["total"] == 0


def test_create_user_command(client, settings, monkeypatch, capsys):
    monkeypatch.setenv("API_KEY_SECRET", settings.api_key_secret)
    monkeypatch.setenv("DATABASE_PATH", settings.database_path)

    assert create_user.main(["leyla"]) == 0
    key = capsys.readouterr().out.strip()
    assert client.get("/v1/events", headers={"X-API-Key": key}).status_code == 200

    conn = connect(settings.database_path)
    stored = conn.execute("SELECT key_hash FROM users").fetchone()[0]
    conn.close()
    assert key not in stored

    assert create_user.main(["leyla"]) == 1
    assert create_user.main([]) == 2
