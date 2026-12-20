"""Tests for event CRUD, validation, pagination and search."""
import pytest


# ------------------------------------------------------------------- create
def test_create_event_returns_201_with_generated_fields(client, auth_headers, event_payload):
    """A valid event is saved and returned with an id and created_at."""
    response = client.post("/events", json=event_payload, headers=auth_headers)
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Python Workshop"
    assert body["id"] > 0
    assert "created_at" in body


@pytest.mark.parametrize(

    "bad_fields",
    [
        {"title": ""},                      # empty title
        {"title": "   "},                   # only spaces
        {"max_capacity": 0},                # must be > 0
        {"max_capacity": -5},               # negative
        {"event_date": "not-a-date"},       # invalid date
        {"location": ""},                   # empty location
    ],
)
def test_create_event_with_invalid_data_returns_422(client, auth_headers, event_payload, bad_fields):
    """Each kind of invalid input is rejected with 422."""
    response = client.post("/events", json={**event_payload, **bad_fields}, headers=auth_headers)
    assert response.status_code == 422



def test_create_event_with_missing_required_field_returns_422(client, auth_headers, event_payload):
    """Leaving out a required field is rejected."""
    del event_payload["title"]
    response = client.post("/events", json=event_payload, headers=auth_headers)
    assert response.status_code == 422


# --------------------------------------------------------------------- read
def test_list_events_is_public(client, event):
    """Anyone can list events without logging in."""
    response = client.get("/events")
    assert response.status_code == 200
    assert [e["id"] for e in response.json()] == [event["id"]]


def test_get_event_returns_200(client, event):

    """A single event can be fetched by id without logging in."""
    response = client.get(f"/events/{event['id']}")
    assert response.status_code == 200
    assert response.json()["title"] == "Python Workshop"


def test_get_missing_event_returns_404(client):
    """Unknown ids give 404 with a readable message."""
    response = client.get("/events/999")
    assert response.status_code == 404
    assert "999" in response.json()["detail"]


# ------------------------------------------------------------------- update
def test_update_event_returns_200(client, auth_headers, event, event_payload):
    """PUT replaces the event's details."""

    response = client.put(
        f"/events/{event['id']}", json={**event_payload, "title": "New Title"}, headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["title"] == "New Title"
    assert client.get(f"/events/{event['id']}").json()["title"] == "New Title"


def test_update_missing_event_returns_404(client, auth_headers, event_payload):
    """Updating an event that does not exist gives 404."""
    assert client.put("/events/999", json=event_payload, headers=auth_headers).status_code == 404


def test_update_event_requires_login(client, event, event_payload):
    """PUT without a token gives 401."""
    assert client.put(f"/events/{event['id']}", json=event_payload).status_code == 401



def test_cannot_lower_capacity_below_registrations(client, auth_headers, event, event_payload):
    """Capacity cannot drop below the number of people already registered."""
    for i in range(2):
        client.post(
            f"/events/{event['id']}/registrations",
            json={"employee_name": f"P{i}", "employee_email": f"p{i}@acme.com"},
        )
    response = client.put(
        f"/events/{event['id']}", json={**event_payload, "max_capacity": 1}, headers=auth_headers
    )
    assert response.status_code == 409


# ------------------------------------------------------------------- delete

def test_delete_event_returns_204_then_404(client, auth_headers, event):
    """After deleting, the event is gone."""
    assert client.delete(f"/events/{event['id']}", headers=auth_headers).status_code == 204
    assert client.get(f"/events/{event['id']}").status_code == 404


def test_delete_missing_event_returns_404(client, auth_headers):
    """Deleting an unknown id gives 404."""
    assert client.delete("/events/999", headers=auth_headers).status_code == 404


def test_delete_event_requires_login(client, event):
    """DELETE without a token gives 401 and the event survives."""
    assert client.delete(f"/events/{event['id']}").status_code == 401
    assert client.get(f"/events/{event['id']}").status_code == 200



def test_deleting_event_removes_its_registrations(client, auth_headers, event):
    """Registrations are deleted together with their event (cascade)."""
    client.post(
        f"/events/{event['id']}/registrations",
        json={"employee_name": "Ali", "employee_email": "ali@acme.com"},
    )
    client.delete(f"/events/{event['id']}", headers=auth_headers)
    assert client.get(f"/events/{event['id']}/registrations").status_code == 404


# --------------------------------------------------- pagination and filtering
@pytest.fixture
def twelve_events(client, auth_headers, event_payload):
    """Twelve events on consecutive days; number 5 is a 'Python Workshop'."""
    for i in range(1, 13):

        title = "Python Workshop" if i == 5 else f"Team Event {i}"
        payload = {**event_payload, "title": title, "event_date": f"2026-11-{10 + i}T10:00:00Z"}
        assert client.post("/events", json=payload, headers=auth_headers).status_code == 201


def test_default_page_size_is_ten(client, twelve_events):
    """Without parameters at most 10 events are returned."""
    assert len(client.get("/events").json()) == 10


def test_pages_do_not_overlap(client, twelve_events):
    """skip/limit walk through the list without repeats or gaps."""
    page1 = client.get("/events?skip=0&limit=5").json()
    page2 = client.get("/events?skip=5&limit=5").json()
    page3 = client.get("/events?skip=10&limit=5").json()
    ids = [e["id"] for e in page1 + page2 + page3]

    assert (len(page1), len(page2), len(page3)) == (5, 5, 2)
    assert len(set(ids)) == 12


@pytest.mark.parametrize("query", ["limit=0", "limit=1000", "skip=-1"])
def test_invalid_pagination_returns_422(client, query):
    """Out-of-range skip/limit values are rejected."""
    assert client.get(f"/events?{query}").status_code == 422


def test_title_filter_is_case_insensitive_partial_match(client, twelve_events):
    """'PYTH' finds 'Python Workshop' whatever the letter case."""
    titles = [e["title"] for e in client.get("/events?title=PYTH").json()]
    assert titles == ["Python Workshop"]



def test_date_filter_returns_only_that_day(client, twelve_events):
    """date=2026-11-15 matches the single event on that day."""
    events = client.get("/events?date=2026-11-15").json()
    assert [e["title"] for e in events] == ["Python Workshop"]


def test_title_and_date_filters_combine(client, twelve_events):
    """Both filters must match."""
    assert len(client.get("/events?title=python&date=2026-11-15").json()) == 1
    assert client.get("/events?title=python&date=2026-11-11").json() == []


def test_invalid_date_filter_returns_422(client):
    """A malformed date is rejected."""
    assert client.get("/events?date=abc").status_code == 422