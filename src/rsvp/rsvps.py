import sqlite3
from datetime import UTC, datetime

from fastapi import APIRouter
from pydantic import BaseModel

from .auth import Conn, User
from .db import transaction
from .errors import ApiError, documented
from .events import EventId, RsvpStatus, find_event, to_db_time

router = APIRouter(
    prefix="/v1/events/{event_id}/rsvp",
    tags=["rsvp"],
    responses=documented(401, 404, 409, 422, 429),
)


class Rsvp(BaseModel):
    event_id: int
    status: RsvpStatus


def find_open_event(conn: sqlite3.Connection, event_id: int) -> sqlite3.Row:
    event = find_event(conn, event_id)
    if event["starts_at"] <= to_db_time(datetime.now(UTC)):
        raise ApiError(409, "event_started", "The event has already started")
    return event


def find_rsvp(conn: sqlite3.Connection, event_id: int, user_id: int) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT id, status FROM rsvps WHERE event_id = ? AND user_id = ?", (event_id, user_id)
    ).fetchone()


@router.put("")
def join_event(event_id: EventId, conn: Conn, user: User) -> Rsvp:
    """Join an event, or its waiting list when it is full. Safe to repeat."""
    with transaction(conn):
        event = find_open_event(conn, event_id)
        existing = find_rsvp(conn, event_id, user["id"])
        if existing:
            return Rsvp(event_id=event_id, status=existing["status"])
        going = conn.execute(
            "SELECT count(*) FROM rsvps WHERE event_id = ? AND status = 'going'", (event_id,)
        ).fetchone()[0]
        status = "going" if going < event["capacity"] else "waitlisted"
        conn.execute(
            "INSERT INTO rsvps (event_id, user_id, status) VALUES (?, ?, ?)",
            (event_id, user["id"], status),
        )
    return Rsvp(event_id=event_id, status=status)


@router.delete("", status_code=204)
def leave_event(event_id: EventId, conn: Conn, user: User) -> None:
    """Cancel attendance. The first person on the waiting list takes the freed place."""
    with transaction(conn):
        find_open_event(conn, event_id)
        rsvp = find_rsvp(conn, event_id, user["id"])
        if rsvp is None:
            raise ApiError(404, "rsvp_not_found", "You have not joined this event")
        conn.execute("DELETE FROM rsvps WHERE id = ?", (rsvp["id"],))
        if rsvp["status"] == "going":
            conn.execute(
                "UPDATE rsvps SET status = 'going' WHERE id ="
                " (SELECT min(id) FROM rsvps WHERE event_id = ? AND status = 'waitlisted')",
                (event_id,),
            )
