import hashlib
import hmac
import secrets
import sqlite3
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import APIKeyHeader

from .db import connect
from .errors import ApiError

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def hash_key(key: str, secret: str) -> str:
    return hmac.new(secret.encode(), key.encode(), hashlib.sha256).hexdigest()


def create_user(conn: sqlite3.Connection, name: str, secret: str) -> str:
    """Add a user and return the API key. Only its hash is stored."""
    key = secrets.token_urlsafe(32)
    conn.execute("INSERT INTO users (name, key_hash) VALUES (?, ?)", (name, hash_key(key, secret)))
    return key


def get_conn(request: Request):
    conn = connect(request.app.state.settings.database_path)
    try:
        yield conn
    finally:
        conn.close()


Conn = Annotated[sqlite3.Connection, Depends(get_conn)]


def current_user(
    request: Request, conn: Conn, key: Annotated[str | None, Depends(api_key_header)]
) -> sqlite3.Row:
    user = None
    if key:
        key_hash = hash_key(key, request.app.state.settings.api_key_secret)
        user = conn.execute("SELECT id, name FROM users WHERE key_hash = ?", (key_hash,)).fetchone()
    if user is None:
        raise ApiError(401, "unauthorized", "Missing or unknown API key")
    request.state.user_id = user["id"]
    return user


User = Annotated[sqlite3.Row, Depends(current_user)]
