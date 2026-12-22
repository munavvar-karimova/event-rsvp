# Event RSVP Service

A small REST service for publishing events and recording who is attending.

Author: Munavvar Karimova (individual work), group M636i

## Run locally

Needs Python 3.13.

```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
export API_KEY_SECRET=$(openssl rand -hex 32)
PYTHONPATH=src python -m rsvp
```

Run the tests with `pytest`.

## API keys

Create a user, and the command prints the key once:

```
PYTHONPATH=src python -m rsvp.create_user leyla
```

Send it in the `X-API-Key` header of every `/v1` request.
