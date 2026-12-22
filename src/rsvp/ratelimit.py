import time
from collections import Counter

from fastapi import FastAPI, Request

from .errors import error_response

WINDOW = 60  # seconds


class RateLimiter:
    """Counts requests per client in fixed one-minute windows."""

    def __init__(self, limit: int):
        self.limit = limit
        self.window = 0
        self.counts: Counter[str] = Counter()

    def allow(self, client: str, now: float) -> bool:
        window = int(now // WINDOW)
        if window != self.window:
            self.window = window
            self.counts.clear()
        self.counts[client] += 1
        return self.counts[client] <= self.limit


def add_rate_limit(app: FastAPI, limit: int) -> None:
    limiter = RateLimiter(limit)

    @app.middleware("http")
    async def check_rate(request: Request, call_next):
        client = request.client.host if request.client else "unknown"
        now = time.time()
        if request.url.path.startswith("/v1") and not limiter.allow(client, now):
            retry_after = str(WINDOW - int(now % WINDOW))
            return error_response(
                429, "rate_limited", "Too many requests", headers={"Retry-After": retry_after}
            )
        return await call_next(request)
