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
