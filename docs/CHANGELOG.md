# Changelog

Versions follow [semantic versioning](https://semver.org).

## 0.3.0

- `PUT` and `DELETE /v1/events/{event_id}/rsvp` for joining and leaving an event.
- Waiting list: when an event is full people are queued, and the first one moves up when a place
  is freed.
- `GET /v1/events/{event_id}` shows attendance counts, and the attendee list to the organizer.

## 0.2.0

- `POST /v1/events`, `GET /v1/events` (paginated) and `GET /v1/events/{event_id}`.
- API key authentication through the `X-API-Key` header.
- `rsvp.create_user` command for issuing keys.

## 0.1.0

- Project skeleton: configuration from environment variables, SQLite schema, `/health` endpoint.
- Common error format and JSON request logs.
- Dockerfile and CI pipeline (lint, tests with coverage, dependency scan, image build).
