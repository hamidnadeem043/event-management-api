"""Business logic and database operations for events."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Event
from schemas import EventCreate, EventUpdate


class EventNotFoundError(Exception):
    """Raised when an event id does not exist (main.py turns this into a 404)."""

    def __init__(self, event_id: int):
        self.event_id = event_id
        super().__init__(f"Event with id {event_id} not found")



async def create_event(db: AsyncSession, data: EventCreate) -> Event:
    """Insert a new event and return it."""
    event = Event(**data.model_dump())
    db.add(event)
    await db.commit()
    await db.refresh(event)  # load DB-generated values (id, created_at)
    return event


async def list_events(db: AsyncSession) -> list[Event]:
    """Return all events, soonest first."""
    result = await db.execute(select(Event).order_by(Event.event_date))
    return list(result.scalars().all())


async def get_event(db: AsyncSession, event_id: int) -> Event:

    """Return one event or raise EventNotFoundError."""
    event = await db.get(Event, event_id)
    if event is None:
        raise EventNotFoundError(event_id)
    return event


async def update_event(db: AsyncSession, event_id: int, data: EventUpdate) -> Event:
    """Replace all editable fields of an event."""
    event = await get_event(db, event_id)  # reuse: no duplicated 404 logic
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