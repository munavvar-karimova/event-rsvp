# Event RSVP Service

A small REST service for publishing events and recording who is attending. Each event has a limited
number of places. When they run out, people go to a waiting list, and if somebody cancels, the first
person in the queue gets the place.

**Author:** Munavvar Karimova (individual work)
**Group:** M636i

Written in Python 3.13 with FastAPI and SQLite.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/v1/events` | Publish an event |
| GET | `/v1/events` | List upcoming events (`limit`, `offset`) |
| GET | `/v1/events/{event_id}` | Event details and attendance |
| PUT | `/v1/events/{event_id}/rsvp` | Join the event or its waiting list |
| DELETE | `/v1/events/{event_id}/rsvp` | Cancel |
| GET | `/health` | Health check, no key needed |

The full description is in [docs/openapi.yaml](docs/openapi.yaml). A running service also shows it
at `/docs`.

Errors always look like this:

```json
{"error": {"code": "event_not_found", "message": "There is no event with this id", "details": []}}
```

## Run with Docker

```
cp .env.example .env          # then set API_KEY_SECRET, e.g. to the output of: openssl rand -hex 32
docker compose up --build
```

The service listens on http://localhost:8000. Without Compose:

```
docker build -t event-rsvp .
docker run --name rsvp -p 8000:8000 -v rsvp-data:/data -e API_KEY_SECRET=<your secret> event-rsvp
```

## Run without Docker

```
python -m venv .venv
source .venv/bin/activate     # Windows: use Git Bash and .venv/Scripts/activate
pip install -r requirements-dev.txt
export PYTHONPATH=src
export API_KEY_SECRET=<your secret>
python -m rsvp
```

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `API_KEY_SECRET` | none, required | Secret for hashing API keys, at least 16 characters |
| `PORT` | 8000 | Port to listen on (with Compose: the port on your machine) |
| `DATABASE_PATH` | `rsvp.db`, in the container `/data/rsvp.db` | SQLite file |
| `LOG_LEVEL` | INFO | Log level |
| `RATE_LIMIT_PER_MINUTE` | 120 | Requests per minute for one client address |

`.env` is read by Docker Compose only. Without Docker, export the variables.

## Getting and using an API key

Keys are issued on the server, one per user. The command prints the key once, and only its hash is
stored.

```
docker compose exec rsvp python -m rsvp.create_user leyla     # Compose
docker exec rsvp python -m rsvp.create_user leyla             # docker run
python -m rsvp.create_user leyla                              # without Docker, same variables set
```

Send the key in the `X-API-Key` header:

```
curl -X POST http://localhost:8000/v1/events \
  -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"title": "Python meetup", "location": "Room 204", "starts_at": "2027-03-01T18:00:00+04:00", "capacity": 2}'

curl -X PUT http://localhost:8000/v1/events/1/rsvp -H "X-API-Key: $KEY"
```

## Tests and checks

```
pytest                                   # tests with coverage, fails under 85%
ruff check . && ruff format --check .
pip-audit -r requirements.txt
python scripts/export_openapi.py         # after API changes (needs PYTHONPATH=src)
```

The same checks run in [GitHub Actions](.github/workflows/ci.yml) on every push and pull request,
together with an image build. One test compares `docs/openapi.yaml` with the application, so the
file cannot fall behind the code.

## Documents

- [OpenAPI specification](docs/openapi.yaml)
- [Security notes](docs/SECURITY.md)
- [Service level objectives](docs/SLO.md)
- [Changelog](docs/CHANGELOG.md)
