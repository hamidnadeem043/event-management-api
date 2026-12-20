"""Business logic and database operations for events and registrations."""
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from models import Event, Registration
from schemas import EventCreate, EventUpdate, RegistrationCreate


# ------------------------------------------------------------------ exceptions
# The service layer raises these; main.py maps each family to an HTTP status.
class NotFoundError(Exception):
    """Base class for 'resource does not exist' errors (HTTP 404)."""


class ConflictError(Exception):

    """Base class for 'request conflicts with current state' errors (HTTP 409)."""


class EventNotFoundError(NotFoundError):
    """The requested event id does not exist."""

    def __init__(self, event_id: int):
        super().__init__(f"Event with id {event_id} not found")


class RegistrationNotFoundError(NotFoundError):
    """The requested registration id does not exist."""

    def __init__(self, registration_id: int):
        super().__init__(f"Registration with id {registration_id} not found")



class DuplicateRegistrationError(ConflictError):
    """This employee is already registered for this event."""

    def __init__(self, email: str):
        super().__init__(f"{email} is already registered for this event")


class EventFullError(ConflictError):
    """The event has reached its maximum capacity."""

    def __init__(self, event_id: int, capacity: int):
        super().__init__(f"Event {event_id} is full (capacity {capacity})")


class CapacityTooLowError(ConflictError):

    """New capacity would be smaller than the number of existing registrations."""

    def __init__(self, registered: int):
        super().__init__(f"Cannot set capacity below current registrations ({registered})")


# ---------------------------------------------------------------------- events
async def create_event(db: AsyncSession, data: EventCreate) -> Event:
    """Insert a new event and return it."""
    event = Event(**data.model_dump())
    db.add(event)
    await db.commit()
    await db.refresh(event)  # load DB-generated values (id, created_at)
    return event



async def list_events(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 10,
    title: str | None = None,
    event_date: date | None = None,
) -> list[Event]:
    """Return events, soonest first, with optional filters and pagination.

    title      -- case-insensitive "contains" match (e.g. "python" finds "Python Workshop")
    event_date -- only events happening on this calendar day (UTC)
    skip/limit -- pagination: skip N rows, then return at most `limit` rows
    """
    query = select(Event)
    if title:
        # autoescape=True makes "%" and "_" in the search text match literally

        query = query.where(Event.title.icontains(title, autoescape=True))
    if event_date:
        # A day is the half-open range [00:00, next day 00:00) in UTC.
        day_start = datetime.combine(event_date, time.min, tzinfo=timezone.utc)
        query = query.where(
            Event.event_date >= day_start,
            Event.event_date < day_start + timedelta(days=1),
        )
    # id is a tie-breaker so pages never overlap when two events share a date
    query = query.order_by(Event.event_date, Event.id).offset(skip).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())


async def get_event(db: AsyncSession, event_id: int, lock: bool = False) -> Event:
    """Return one event or raise EventNotFoundError.

    lock=True adds SELECT ... FOR UPDATE, so concurrent requests for the same
    event wait for each other (prevents two people taking the last seat).
    """
    event = await db.get(Event, event_id, with_for_update=lock)
    if event is None:
        raise EventNotFoundError(event_id)
    return event



async def count_registrations(db: AsyncSession, event_id: int) -> int:
    """How many people are registered for the event."""
    result = await db.execute(
        select(func.count()).select_from(Registration).where(Registration.event_id == event_id)
    )
    return result.scalar_one()


async def update_event(db: AsyncSession, event_id: int, data: EventUpdate) -> Event:
    """Replace all editable fields of an event."""
    event = await get_event(db, event_id, lock=True)
    registered = await count_registrations(db, event_id)
    if data.max_capacity < registered:
        raise CapacityTooLowError(registered)

    for field, value in data.model_dump().items():
        setattr(event, field, value)
    await db.commit()
    await db.refresh(event)
    return event


async def delete_event(db: AsyncSession, event_id: int) -> None:
    """Delete an event (its registrations are removed by cascade)."""
    event = await get_event(db, event_id)
    await db.delete(event)
    await db.commit()


# --------------------------------------------------------------- registrations
async def register_for_event(

    db: AsyncSession, event_id: int, data: RegistrationCreate
) -> Registration:
    """Register an employee, enforcing: event exists, no duplicates, capacity."""
    # 1. Event must exist (404). Lock its row so the capacity check is race-free.
    event = await get_event(db, event_id, lock=True)

    # 2. Same employee cannot register twice (409).
    existing = await db.execute(
        select(Registration.id).where(
            Registration.event_id == event_id,
            Registration.employee_email == data.employee_email,
        )
    )
    if existing.first() is not None:
        raise DuplicateRegistrationError(data.employee_email)


    # 3. Capacity must not be exceeded (409).
    if await count_registrations(db, event_id) >= event.max_capacity:
        raise EventFullError(event_id, event.max_capacity)

    registration = Registration(event_id=event_id, **data.model_dump())
    db.add(registration)
    try:
        await db.commit()
    except IntegrityError:  # safety net: the DB unique constraint caught a duplicate
        await db.rollback()
        raise DuplicateRegistrationError(data.employee_email)
    await db.refresh(registration)
    return registration


async def list_registrations(
    db: AsyncSession, event_id: int, skip: int = 0, limit: int = 10
) -> list[Registration]:
    """Registrations of an event, paginated (404 if the event does not exist)."""
    await get_event(db, event_id)
    result = await db.execute(
        select(Registration)
        .where(Registration.event_id == event_id)
        .order_by(Registration.id)
        .offset(skip)
        .limit(limit)
    )
    return list(result.scalars().all())


async def cancel_registration(db: AsyncSession, registration_id: int) -> None:
    """Cancel (delete) a registration."""
    registration = await db.get(Registration, registration_id)
    if registration is None:
        raise RegistrationNotFoundError(registration_id)
    await db.delete(registration)
    await db.commit()