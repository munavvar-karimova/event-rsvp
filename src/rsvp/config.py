import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    api_key_secret: str
    port: int
    database_path: str
    log_level: str
    rate_limit: int


def load_settings() -> Settings:
    secret = os.environ.get("API_KEY_SECRET", "")
    if len(secret) < 16:
        raise RuntimeError("API_KEY_SECRET must be set and at least 16 characters long")
    return Settings(
        api_key_secret=secret,
        port=int(os.environ.get("PORT", "8000")),
        database_path=os.environ.get("DATABASE_PATH", "rsvp.db"),
        log_level=os.environ.get("LOG_LEVEL", "INFO").upper(),
        rate_limit=int(os.environ.get("RATE_LIMIT_PER_MINUTE", "120")),
    )
