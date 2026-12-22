# Security notes

## What needs protecting

The service stores user names, who is going to which event, and hashes of API keys. The most
sensitive part is the attendance data, because it shows where a person will be and when. An API key
is enough to act as its owner, so a leaked key is the most likely way for something to go wrong.

## Risks and measures

| Risk | Measure |
|---|---|
| Request without valid credentials | Every `/v1` endpoint needs a key in `X-API-Key`, otherwise the answer is 401. Only `/health`, `/docs`, `/redoc` and `/openapi.json` are open, and they contain no user data. |
| Stolen database file | Keys are 256-bit random values and only their HMAC-SHA256 hash is stored. The HMAC secret is kept outside the database. |
| One user reading or changing another user's data | The user is always taken from the key, never from the request. A user can add or cancel only their own attendance. The attendee list is returned only to the organizer of the event; others see counts. |
| SQL injection | All values are passed as query parameters. |
| Malformed or oversized values | Types, lengths, ranges and dates are checked before any database call, and unknown fields in the body are rejected. |
| Key guessing and request floods | Requests to `/v1` are limited per client address (120 per minute by default). Rejected logins count too. |
| Overbooking through parallel requests | The free-place check and the insert run in one write transaction. |
| Internal details in error messages | Unexpected errors return a generic 500. The stack trace goes only to the log. |
| Secrets in the repository | `API_KEY_SECRET` is read from the environment and the service does not start without it. `.env` and database files are in `.gitignore`. Keys are not written to the log. |
| Compromised container | The process runs as an unprivileged user. |

## Dependency scan

`pip-audit` runs in the pipeline on every push and pull request and fails the build if it finds a
known vulnerability.

Scan of 20 December 2026, `pip-audit -r requirements.txt` (3 direct dependencies, 14 packages with
transitive ones): **no known vulnerabilities found**. The same command for `requirements-dev.txt`
also found nothing. There were no findings to act on. If one appears, the plan is to upgrade the
package in its own pull request. If no fixed version exists, the finding is recorded here with the
reason why it does or does not affect this service.

The scan covers Python packages only, not the operating system packages in the base image.

## Known limits

- The service speaks plain HTTP. Outside a local network it has to run behind a proxy that adds TLS,
  because the key is sent in a header.
- Behind such a proxy all requests come from one address, so the rate limit would have to move to
  the proxy. The proxy should also limit the size of request bodies.
- Keys do not expire and there is no command for revoking them. Changing `API_KEY_SECRET` makes all
  keys invalid at once.
