from dataclasses import replace

from fastapi.testclient import TestClient

from rsvp.main import create_app
from rsvp.ratelimit import RateLimiter


def test_limiter_counts_per_client_and_resets():
    limiter = RateLimiter(limit=2)
    assert [limiter.allow("a", 0) for _ in range(3)] == [True, True, False]
    assert limiter.allow("b", 0)
    assert limiter.allow("a", 60)


def test_too_many_requests(settings, monkeypatch):
    monkeypatch.setattr("rsvp.ratelimit.time.time", lambda: 600.0)
    client = TestClient(create_app(replace(settings, rate_limit=3)))
    codes = [client.get("/v1/events").status_code for _ in range(4)]
    assert codes == [401, 401, 401, 429]

    response = client.get("/v1/events")
    assert response.json()["error"]["code"] == "rate_limited"
    assert response.headers["Retry-After"] == "60"
    assert client.get("/health").status_code == 200
