"""Shared pytest setup: a throwaway in-memory database and helper fixtures.

The environment variables below are set BEFORE the app is imported, so the
tests can never touch your real (Neon) database.
"""
import os

os.environ["DATABASE_URL"] = "sqlite+aiosqlite://"  # in-memory test database
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-only-0123456789abcdef"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from db import Base, engine  # noqa: E402
from main import app  # noqa: E402



async def _reset_database():
    """Drop and re-create every table so each test starts with an empty database."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)


@pytest.fixture
def client():
    """A test client talking to the app, with a fresh empty database."""
    with TestClient(app) as test_client:
        test_client.portal.call(_reset_database)
        yield test_client
        test_client.portal.call(engine.dispose)  # close DB connections cleanly



@pytest.fixture
def auth_headers(client):
    """Register + log in a user and return the Authorization header for them."""
    client.post("/auth/register", json={"username": "tester", "password": "StrongPass123"})
    response = client.post(
        "/auth/login", data={"username": "tester", "password": "StrongPass123"}
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def event_payload():
    """A valid request body for creating an event (capacity 2 keeps 'full' tests short)."""
    return {
        "title": "Python Workshop",

        "description": "Hands-on intro",
        "event_date": "2026-11-20T10:00:00Z",
        "location": "Room A",
        "max_capacity": 2,
    }


@pytest.fixture
def event(client, auth_headers, event_payload):
    """An event that already exists in the database (returned as a dict)."""
    response = client.post("/events", json=event_payload, headers=auth_headers)
    assert response.status_code == 201
    return response.json()