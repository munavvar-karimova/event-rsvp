from concurrent.futures import ThreadPoolExecutor

import pytest

from rsvp.db import connect


@pytest.fixture
def organizer(login):
    return login("organizer")


@pytest.fixture
def url(organizer, event_body):
    """Address of an event with two places."""
    event = organizer.post("/v1/events", json=event_body).json()
    return f"/v1/events/{event['id']}"


def join(client, url):
    return client.put(f"{url}/rsvp").json()["status"]


def test_people_over_capacity_are_waitlisted(login, organizer, url):
    assert join(login("leyla"), url) == "going"
    assert join(login("murad"), url) == "going"
    assert join(login("nigar"), url) == "waitlisted"
    event = organizer.get(url).json()
    assert (event["going"], event["waitlisted"]) == (2, 1)


def test_joining_twice_changes_nothing(login, url):
    leyla = login("leyla")
    assert join(leyla, url) == "going"
    assert join(leyla, url) == "going"
    event = leyla.get(url).json()
    assert event["going"] == 1
    assert event["my_status"] == "going"


def test_first_in_queue_gets_the_freed_place(login, url):
    people = [login(name) for name in ("leyla", "murad", "nigar", "orxan")]
    for person in people:
        join(person, url)
    assert people[0].delete(f"{url}/rsvp").status_code == 204
    assert people[0].get(url).json()["my_status"] is None
    assert people[2].get(url).json()["my_status"] == "going"
    assert people[3].get(url).json()["my_status"] == "waitlisted"


def test_leaving_the_queue_promotes_nobody(login, url):
    people = [login(name) for name in ("leyla", "murad", "nigar", "orxan")]
    for person in people:
        join(person, url)
    people[2].delete(f"{url}/rsvp")
    assert people[3].get(url).json()["my_status"] == "waitlisted"


def test_only_organizer_sees_names(login, organizer, url):
    leyla = login("leyla")
    join(leyla, url)
    assert leyla.get(url).json()["attendees"] is None
    assert organizer.get(url).json()["attendees"] == [{"name": "leyla", "status": "going"}]


def test_cannot_cancel_for_someone_else(login, organizer, url):
    join(login("leyla"), url)
    response = login("murad").delete(f"{url}/rsvp")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "rsvp_not_found"
    assert organizer.get(url).json()["going"] == 1


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
def test_missing_event(login, method):
    response = login("leyla").request(method, "/v1/events/99/rsvp")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "event_not_found"


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
def test_key_is_required(client, url, method):
    assert client.request(method, f"{url}/rsvp").status_code == 401


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
def test_started_event_is_closed(login, settings, url, method):
    leyla = login("leyla")
    join(leyla, url)
    conn = connect(settings.database_path)
    conn.execute("UPDATE events SET starts_at = '2020-01-01T10:00:00+00:00'")
    conn.close()
    response = leyla.request(method, f"{url}/rsvp")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "event_started"


def test_parallel_requests_do_not_overbook(login, organizer, url):
    people = [login(f"user{i}") for i in range(12)]
    with ThreadPoolExecutor(12) as pool:
        statuses = list(pool.map(lambda person: join(person, url), people))
    assert statuses.count("going") == 2
    assert organizer.get(url).json()["waitlisted"] == 10
