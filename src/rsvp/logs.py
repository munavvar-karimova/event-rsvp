import json
import logging
import time
import uuid
from datetime import UTC, datetime

from fastapi import FastAPI, Request

from .errors import error_response

log = logging.getLogger("rsvp")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            **getattr(record, "fields", {}),
        }
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry)


def setup_logging(level: str) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=level, handlers=[handler], force=True)


def add_request_logging(app: FastAPI) -> None:
    @app.middleware("http")
    async def log_request(request: Request, call_next):
        request_id = uuid.uuid4().hex
        fields = {
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
        }
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            log.exception("unhandled error", extra={"fields": fields})
            response = error_response(500, "internal_error", "Something went wrong")
        fields["status"] = response.status_code
        fields["duration_ms"] = round((time.perf_counter() - start) * 1000, 1)
        fields["user_id"] = getattr(request.state, "user_id", None)
        log.info("request", extra={"fields": fields})
        response.headers["X-Request-ID"] = request_id
        return response
