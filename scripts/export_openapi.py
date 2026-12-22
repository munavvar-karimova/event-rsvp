"""Write the OpenAPI description of the app to docs/openapi.yaml."""

import tempfile
from pathlib import Path

import yaml

from rsvp.config import Settings
from rsvp.main import create_app

TARGET = Path("docs/openapi.yaml")


def spec() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        settings = Settings(
            api_key_secret="unused-for-export",  # noqa: S106
            port=8000,
            database_path=f"{tmp}/spec.db",
            log_level="INFO",
            rate_limit=120,
        )
        return create_app(settings).openapi()


if __name__ == "__main__":
    TARGET.write_text(yaml.safe_dump(spec(), sort_keys=False, allow_unicode=True))
