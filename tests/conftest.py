import pytest
from fastapi.testclient import TestClient

from rsvp.config import Settings
from rsvp.main import create_app


@pytest.fixture
def settings(tmp_path):
    return Settings(
        api_key_secret="test-secret-test-secret",
        port=8000,
        database_path=str(tmp_path / "test.db"),
        log_level="INFO",
    )


@pytest.fixture
def app(settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    return TestClient(app)
