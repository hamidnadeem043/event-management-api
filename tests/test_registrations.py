"""Tests for event registrations and the business rules around them."""

ALI = {"employee_name": "Ali Khan", "employee_email": "ali@acme.com"}
SARA = {"employee_name": "Sara Ahmed", "employee_email": "sara@acme.com"}
OMAR = {"employee_name": "Omar Shah", "employee_email": "omar@acme.com"}


def register(client, event_id, person):
    """Helper: register a person for an event and return the response."""
    return client.post(f"/events/{event_id}/registrations", json=person)


def test_register_returns_201(client, event):
    """A valid registration is saved."""
    response = register(client, event["id"], ALI)
    assert response.status_code == 201

    assert response.json()["event_id"] == event["id"]
    assert response.json()["employee_email"] == "ali@acme.com"


def test_email_is_normalised_to_lowercase(client, event):
    """Emails are stored in lower case."""
    response = register(client, event["id"], {**ALI, "employee_email": "ALI@Acme.com"})
    assert response.json()["employee_email"] == "ali@acme.com"


def test_duplicate_registration_returns_409(client, event):
    """The same employee cannot register twice for one event."""
    register(client, event["id"], ALI)
    response = register(client, event["id"], ALI)
    assert response.status_code == 409
    assert "already registered" in response.json()["detail"]



def test_duplicate_detection_ignores_email_case(client, event):
    """ALI@ACME.COM is the same person as ali@acme.com."""
    register(client, event["id"], ALI)
    response = register(client, event["id"], {**ALI, "employee_email": "ALI@ACME.COM"})
    assert response.status_code == 409


def test_same_employee_can_join_different_events(client, auth_headers, event, event_payload):
    """The duplicate rule is per event, not global."""
    other = client.post("/events", json=event_payload, headers=auth_headers).json()
    assert register(client, event["id"], ALI).status_code == 201
    assert register(client, other["id"], ALI).status_code == 201



def test_registration_beyond_capacity_returns_409(client, event):
    """The event has capacity 2, so the third person is refused."""
    assert register(client, event["id"], ALI).status_code == 201
    assert register(client, event["id"], SARA).status_code == 201
    response = register(client, event["id"], OMAR)
    assert response.status_code == 409
    assert "full" in response.json()["detail"]


def test_register_for_missing_event_returns_404(client):
    """You cannot register for an event that does not exist."""
    assert register(client, 999, ALI).status_code == 404


def test_invalid_email_returns_422(client, event):
    """A malformed email is rejected."""

    response = register(client, event["id"], {**ALI, "employee_email": "notanemail"})
    assert response.status_code == 422


def test_missing_name_returns_422(client, event):
    """employee_name is required."""
    response = client.post(
        f"/events/{event['id']}/registrations", json={"employee_email": "x@acme.com"}
    )
    assert response.status_code == 422


def test_list_registrations_returns_everyone(client, event):
    """GET lists all registrations of the event."""
    register(client, event["id"], ALI)
    register(client, event["id"], SARA)

    response = client.get(f"/events/{event['id']}/registrations")
    assert response.status_code == 200
    assert [r["employee_name"] for r in response.json()] == ["Ali Khan", "Sara Ahmed"]


def test_list_registrations_of_missing_event_returns_404(client):
    """Listing registrations of an unknown event gives 404."""
    assert client.get("/events/999/registrations").status_code == 404


def test_list_registrations_supports_pagination(client, event):
    """skip/limit work on the registrations list too."""
    register(client, event["id"], ALI)
    register(client, event["id"], SARA)
    response = client.get(f"/events/{event['id']}/registrations?skip=1&limit=1")
    assert [r["employee_name"] for r in response.json()] == ["Sara Ahmed"]



def test_cancel_registration_returns_204_then_404(client, event):
    """A registration can be cancelled once."""
    reg_id = register(client, event["id"], ALI).json()["id"]
    assert client.delete(f"/registrations/{reg_id}").status_code == 204
    assert client.delete(f"/registrations/{reg_id}").status_code == 404


def test_cancelling_frees_a_seat(client, event):
    """After a cancellation, someone else can take the seat."""
    first = register(client, event["id"], ALI).json()["id"]
    register(client, event["id"], SARA)
    assert register(client, event["id"], OMAR).status_code == 409
    client.delete(f"/registrations/{first}")
    assert register(client, event["id"], OMAR).status_code == 201