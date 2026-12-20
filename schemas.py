"""Pydantic schemas: validate incoming requests and shape outgoing responses."""
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

# A string that is trimmed first, then must contain at least 1 character.
# So "   " (only spaces) is rejected as an empty title.
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Location = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]


class EventBase(BaseModel):
    """Fields shared by every event schema."""
    title: Title = Field(..., examples=["Python Workshop"])
    description: str | None = Field(None, examples=["Hands-on intro to FastAPI"])
    event_date: datetime = Field(..., examples=["2026-11-20T10:00:00Z"])
    location: Location = Field(..., examples=["Conference Room A"])
    max_capacity: int = Field(..., gt=0, examples=[50])  # must be greater than zero


class EventCreate(EventBase):
    """Request body for POST /events."""


class EventUpdate(EventBase):
    """Request body for PUT /events/{id} (full replacement, so all fields required)."""


class EventResponse(EventBase):
    """What the API returns for an event (adds the database-generated fields)."""
    model_config = ConfigDict(from_attributes=True)  # allow building from ORM objects

    id: int
    created_at: datetime