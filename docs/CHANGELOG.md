# Changelog

Versions follow [semantic versioning](https://semver.org).

## 0.2.0

- `POST /v1/events`, `GET /v1/events` (paginated) and `GET /v1/events/{event_id}`.
- API key authentication through the `X-API-Key` header.
- `rsvp.create_user` command for issuing keys.

## 0.1.0

- Project skeleton: configuration from environment variables, SQLite schema, `/health` endpoint.
- Common error format and JSON request logs.
- Dockerfile and CI pipeline (lint, tests with coverage, dependency scan, image build).
