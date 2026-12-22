import logging
import sqlite3

from fastapi import FastAPI
from pydantic import BaseModel

from . import events, rsvps
from .config import Settings, load_settings
from .db import connect, init_db
from .errors import ApiError, documented, register_error_handlers
from .logs import add_request_logging, setup_logging
from .ratelimit import add_rate_limit

log = logging.getLogger("rsvp")


class Health(BaseModel):
    status: str


def create_app(settings: Settings) -> FastAPI:
    init_db(settings.database_path)
    app = FastAPI(
        title="Event RSVP Service",
        version="1.0.0",
        description="Publish events and keep track of who is attending.",
    )
    app.state.settings = settings
    register_error_handlers(app)
    add_rate_limit(app, settings.rate_limit)
    add_request_logging(app)  # added last, so it also logs rejected requests
    app.include_router(events.router)
    app.include_router(rsvps.router)

    @app.get("/health", tags=["health"], responses=documented(503))
    def health() -> Health:
        """Check that the service is up and can reach its database."""
        try:
            conn = connect(settings.database_path)
            try:
                conn.execute("SELECT 1 FROM events LIMIT 1")
            finally:
                conn.close()
        except sqlite3.Error as exc:
            log.error("health check failed: %s", exc)
            raise ApiError(503, "database_unavailable", "Database is not reachable") from exc
        return Health(status="ok")

    return app


def run() -> None:
    import uvicorn

    settings = load_settings()
    setup_logging(settings.log_level)
    uvicorn.run(
        create_app(settings),
        host="0.0.0.0",  # noqa: S104 - has to be reachable from outside the container
        port=settings.port,
        log_config=None,
        access_log=False,
    )
