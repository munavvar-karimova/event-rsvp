import sqlite3
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Path, Query
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

from .auth import Conn, User
from .errors import ApiError, documented

router = APIRouter(prefix="/v1/events", tags=["events"], responses=documented(401, 422, 429))

RsvpStatus = Literal["going", "waitlisted"]

# SQLite integers are 64-bit, larger ids would raise an error in the driver.
EventId = Annotated[int, Path(ge=1, le=2**63 - 1)]


MAX_AHEAD = timedelta(days=3650)


class EventIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=120)
    location: str = Field(min_length=1, max_length=200)
    starts_at: AwareDatetime = Field(
        description="Needs a time zone; in the future, at most ten years ahead"
    )
    capacity: int = Field(ge=1, le=10_000)

    @field_validator("starts_at")
    @classmethod
    def check_start(cls, value: datetime) -> datetime:
        now = datetime.now(UTC)
        if value <= now:
            raise ValueError("must be in the future")
        if value > now + MAX_AHEAD:
            raise ValueError("must be at most ten years ahead")
        return value


class Event(BaseModel):
    id: int
    title: str
    location: str
    starts_at: datetime
    capacity: int
    organizer: str


class Attendee(BaseModel):
    name: str
    status: RsvpStatus


class EventDetail(Event):
    going: int
    waitlisted: int
    my_status: RsvpStatus | None
    attendees: list[Attendee] | None = Field(description="Only the organizer sees this list")


class EventPage(BaseModel):
    items: list[Event]
    total: int
    limit: int
    offset: int


SELECT_EVENT = """
SELECT e.id, e.title, e.location, e.starts_at, e.capacity, e.organizer_id, u.name AS organizer
FROM events e JOIN users u ON u.id = e.organizer_id
"""


def to_db_time(value: datetime) -> str:
    """Everything is stored in UTC with the same format, so text comparison works."""
    return value.astimezone(UTC).isoformat(timespec="seconds")


def find_event(conn: sqlite3.Connection, event_id: int) -> sqlite3.Row:
    row = conn.execute(SELECT_EVENT + "WHERE e.id = ?", (event_id,)).fetchone()
    if row is None:
        raise ApiError(404, "event_not_found", "There is no event with this id")
    return row


@router.post("", status_code=201, responses=documented(400))
def create_event(body: EventIn, conn: Conn, user: User) -> Event:
    """Publish an event. The caller becomes its organizer."""
    cursor = conn.execute(
        "INSERT INTO events (organizer_id, title, location, starts_at, capacity)"
        " VALUES (?, ?, ?, ?, ?)",
        (user["id"], body.title, body.location, to_db_time(body.starts_at), body.capacity),
    )
    return Event(**find_event(conn, cursor.lastrowid))


@router.get("")
def list_events(
    conn: Conn,
    user: User,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
) -> EventPage:
    """List events that have not started yet, soonest first."""
    now = to_db_time(datetime.now(UTC))
    total = conn.execute("SELECT count(*) FROM events WHERE starts_at > ?", (now,)).fetchone()[0]
    rows = conn.execute(
        SELECT_EVENT + "WHERE e.starts_at > ? ORDER BY e.starts_at, e.id LIMIT ? OFFSET ?",
        (now, limit, offset),
    )
    return EventPage(items=[Event(**row) for row in rows], total=total, limit=limit, offset=offset)


@router.get("/{event_id}", responses=documented(404))
def get_event(event_id: EventId, conn: Conn, user: User) -> EventDetail:
    """Show one event with its attendance. Names are visible to the organizer only."""
    event = find_event(conn, event_id)
    rsvps = conn.execute(
        "SELECT r.user_id, u.name, r.status FROM rsvps r JOIN users u ON u.id = r.user_id"
        " WHERE r.event_id = ? ORDER BY r.id",
        (event_id,),
    ).fetchall()
    statuses = [r["status"] for r in rsvps]
    attendees = None
    if event["organizer_id"] == user["id"]:
        attendees = [Attendee(name=r["name"], status=r["status"]) for r in rsvps]
    return EventDetail(
        **event,
        going=statuses.count("going"),
        waitlisted=statuses.count("waitlisted"),
        my_status=next((r["status"] for r in rsvps if r["user_id"] == user["id"]), None),
        attendees=attendees,
    )
