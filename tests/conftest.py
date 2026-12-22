from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from rsvp.auth import create_user
from rsvp.config import Settings
from rsvp.db import connect
from rsvp.main import create_app


@pytest.fixture
def settings(tmp_path):
    return Settings(
        api_key_secret="test-secret-test-secret",
        port=8000,
        database_path=str(tmp_path / "test.db"),
        log_level="INFO",
        rate_limit=1000,
    )


@pytest.fixture
def app(settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    return TestClient(app)


@pytest.fixture
def login(app, settings):
    """login("leyla") creates the user and returns a client that sends their key."""

    def _login(name):
        conn = connect(settings.database_path)
        key = create_user(conn, name, settings.api_key_secret)
        conn.close()
        return TestClient(app, headers={"X-API-Key": key})

    return _login


@pytest.fixture
def event_body():
    return {
        "title": "Python meetup",
        "location": "Room 204",
        "starts_at": (datetime.now(UTC) + timedelta(days=7)).isoformat(),
        "capacity": 2,
    }
