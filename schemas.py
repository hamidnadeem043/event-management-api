"""Pydantic schemas: validate incoming requests and shape outgoing responses."""
from datetime import datetime
from typing import Annotated

from pydantic import (AfterValidator, BaseModel, ConfigDict, EmailStr, Field,
                      StringConstraints, field_validator)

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

    # ---------------------------------------------------------------- Registrations
PersonName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
# EmailStr checks the format; AfterValidator lower-cases it so that
# "Ali@Acme.com" and "ali@acme.com" count as the same employee.
NormalizedEmail = Annotated[EmailStr, AfterValidator(str.lower)]


class RegistrationCreate(BaseModel):
    """Request body for POST /events/{id}/registrations."""
    employee_name: PersonName = Field(..., examples=["Ayesha Khan"])
    employee_email: NormalizedEmail = Field(..., examples=["ayesha.khan@acme.com"])


class RegistrationResponse(BaseModel):
    """What the API returns for a registration."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    employee_name: str
    employee_email: str
    registered_at: datetime

    

# ------------------------------------------------------------------------ Users
Username = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=3, max_length=50),
    AfterValidator(str.lower),  # "Ali" and "ali" are the same account
]


class UserCreate(BaseModel):
    """Request body for POST /auth/register."""
    username: Username = Field(..., examples=["ayesha"])
    password: str = Field(..., min_length=8, max_length=72, examples=["StrongPass123"])

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        """bcrypt only reads the first 72 BYTES, so reject anything longer."""
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password is too long (max 72 bytes)")
        return value


class UserResponse(BaseModel):
    """A user as returned by the API. The password hash is never included."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str



class Token(BaseModel):
    """Response of POST /auth/login."""
    access_token: str
    token_type: str = "bearer"