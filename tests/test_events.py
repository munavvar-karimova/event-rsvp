from datetime import UTC, datetime, timedelta

import pytest

from rsvp.db import connect


def test_create_and_read_event(login, event_body):
    leyla = login("leyla")
    created = leyla.post("/v1/events", json=event_body)
    assert created.status_code == 201
    event = created.json()
    assert event["title"] == "Python meetup"
    assert event["organizer"] == "leyla"

    read = login("murad").get(f"/v1/events/{event['id']}")
    assert read.status_code == 200
    assert read.json()["id"] == event["id"]


@pytest.mark.parametrize(
    "field, value",
    [
        ("title", ""),
        ("title", "   "),
        ("title", "x" * 121),
        ("location", None),
        ("capacity", 0),
        ("capacity", 10_001),
        ("capacity", "many"),
        ("starts_at", "tomorrow"),
        ("starts_at", "2099-01-01T10:00:00"),
        ("starts_at", "2020-01-01T10:00:00Z"),
        ("starts_at", "9999-12-31T23:59:59-10:00"),
        ("organizer", "somebody else"),
    ],
)
def test_bad_input_is_rejected(login, event_body, field, value):
    response = login("leyla").post("/v1/events", json=event_body | {field: value})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["details"][0]["field"] == f"body.{field}"


def test_malformed_json(login):
    response = login("leyla").post(
        "/v1/events", content="{", headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422


def test_body_that_is_not_utf8(login):
    response = login("leyla").post(
        "/v1/events", content=b"\xff", headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "bad_request"


def test_missing_event(login):
    response = login("leyla").get("/v1/events/99")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "event_not_found"


@pytest.mark.parametrize("event_id", ["abc", "0", str(2**70)])
def test_bad_event_id(login, event_id):
    assert login("leyla").get(f"/v1/events/{event_id}").status_code == 422


def test_list_is_sorted_and_paginated(login, event_body):
    leyla = login("leyla")
    for days in (3, 1, 2):
        starts_at = (datetime.now(UTC) + timedelta(days=days)).isoformat()
        body = event_body | {"title": f"day {days}", "starts_at": starts_at}
        leyla.post("/v1/events", json=body)

    page = leyla.get("/v1/events", params={"limit": 2}).json()
    assert [e["title"] for e in page["items"]] == ["day 1", "day 2"]
    assert page["total"] == 3

    page = leyla.get("/v1/events", params={"limit": 2, "offset": 2}).json()
    assert [e["title"] for e in page["items"]] == ["day 3"]


def test_past_events_are_not_listed(login, event_body, settings):
    leyla = login("leyla")
    leyla.post("/v1/events", json=event_body)
    conn = connect(settings.database_path)
    conn.execute("UPDATE events SET starts_at = '2020-01-01T10:00:00+00:00'")
    conn.close()
    assert leyla.get("/v1/events").json()["total"] == 0


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"offset": -1}])
def test_bad_pagination(login, params):
    assert login("leyla").get("/v1/events", params=params).status_code == 422
