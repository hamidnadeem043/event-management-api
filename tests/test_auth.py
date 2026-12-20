"""Tests for registration, login and JWT-protected routes."""
from datetime import timedelta

import security

USER = {"username": "ayesha", "password": "StrongPass123"}


def test_register_user_returns_201_without_password(client):
    """A new account is created and the response never exposes the password."""
    response = client.post("/auth/register", json=USER)
    assert response.status_code == 201
    assert response.json()["username"] == "ayesha"
    assert "password" not in response.text



def test_register_duplicate_username_returns_409(client):
    """Usernames are unique, ignoring upper/lower case."""
    client.post("/auth/register", json=USER)
    response = client.post("/auth/register", json={**USER, "username": "AYESHA"})
    assert response.status_code == 409


def test_register_short_password_returns_422(client):
    """Passwords shorter than 8 characters are rejected."""
    response = client.post("/auth/register", json={**USER, "password": "short"})
    assert response.status_code == 422


def test_login_returns_bearer_token(client):
    """Correct credentials give an access token."""
    client.post("/auth/register", json=USER)

    response = client.post("/auth/login", data=USER)
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_login_wrong_password_returns_401(client):
    """A wrong password is rejected with 401."""
    client.post("/auth/register", json=USER)
    response = client.post("/auth/login", data={**USER, "password": "WrongPass123"})
    assert response.status_code == 401


def test_login_unknown_user_gives_same_message_as_wrong_password(client):
    """The error must not reveal whether the username exists."""
    client.post("/auth/register", json=USER)

    wrong_pw = client.post("/auth/login", data={**USER, "password": "WrongPass123"})
    no_user = client.post("/auth/login", data={"username": "ghost", "password": "x"})
    assert no_user.status_code == 401
    assert no_user.json() == wrong_pw.json()


def test_protected_route_without_token_returns_401(client, event_payload):
    """Creating an event without logging in is not allowed."""
    response = client.post("/events", json=event_payload)
    assert response.status_code == 401


def test_tampered_token_returns_401(client, auth_headers, event_payload):
    """A token with an altered signature is rejected."""
    bad = {"Authorization": auth_headers["Authorization"][:-3] + "abc"}
    assert client.post("/events", json=event_payload, headers=bad).status_code == 401



def test_expired_token_returns_401(client, auth_headers, event_payload):
    """A token past its expiry time is rejected."""
    expired = security.create_access_token("tester", timedelta(seconds=-5))
    headers = {"Authorization": f"Bearer {expired}"}
    assert client.post("/events", json=event_payload, headers=headers).status_code == 401


def test_token_for_deleted_or_unknown_user_returns_401(client, event_payload):
    """A correctly signed token for a user that does not exist is rejected."""
    token = security.create_access_token("nobody")
    headers = {"Authorization": f"Bearer {token}"}
    assert client.post("/events", json=event_payload, headers=headers).status_code == 401