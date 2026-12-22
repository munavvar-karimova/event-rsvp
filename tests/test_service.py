import json
import logging
import sys
from pathlib import Path

import pytest
import yaml

from export_openapi import spec
from rsvp.config import load_settings
from rsvp.logs import JsonFormatter


def test_health_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_reports_broken_database(client, settings):
    Path(settings.database_path).write_bytes(b"this is not a database" * 100)
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "database_unavailable"


def test_unknown_path_uses_error_format(client):
    response = client.get("/nope")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_wrong_method_uses_error_format(client):
    response = client.post("/health")
    assert response.status_code == 405
    assert response.json()["error"]["code"] == "method_not_allowed"


def test_unexpected_exception_becomes_500(app, client):
    @app.get("/boom")
    def boom():
        raise ValueError("secret detail")

    response = client.get("/boom")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "secret detail" not in response.text
    assert client.get("/health").status_code == 200


def test_requests_are_logged_with_status_and_duration(client, caplog):
    with caplog.at_level(logging.INFO, logger="rsvp"):
        response = client.get("/health")
    record = next(r for r in caplog.records if r.getMessage() == "request")
    assert record.fields["path"] == "/health"
    assert record.fields["status"] == 200
    assert record.fields["duration_ms"] >= 0
    assert record.fields["request_id"] == response.headers["X-Request-ID"]


def test_log_lines_are_json():
    try:
        raise ValueError("x")
    except ValueError:
        record = logging.LogRecord("rsvp", logging.ERROR, "f", 1, "hi %s", ("a",), sys.exc_info())
    record.fields = {"status": 500}
    line = json.loads(JsonFormatter().format(record))
    assert line["message"] == "hi a"
    assert line["status"] == 500
    assert "ValueError" in line["exception"]


def test_settings_come_from_environment(monkeypatch):
    monkeypatch.setenv("API_KEY_SECRET", "x" * 32)
    monkeypatch.setenv("PORT", "9001")
    monkeypatch.setenv("DATABASE_PATH", "/tmp/a.db")  # noqa: S108
    settings = load_settings()
    assert settings.port == 9001
    assert settings.database_path == "/tmp/a.db"  # noqa: S108


def test_missing_secret_stops_startup(monkeypatch):
    monkeypatch.delenv("API_KEY_SECRET", raising=False)
    with pytest.raises(RuntimeError):
        load_settings()


def test_openapi_file_is_up_to_date():
    saved = yaml.safe_load(Path("docs/openapi.yaml").read_text())
    assert saved == spec(), "run: PYTHONPATH=src python scripts/export_openapi.py"
