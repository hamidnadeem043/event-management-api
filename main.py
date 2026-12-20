"""API endpoints and application entry point."""
from contextlib import asynccontextmanager
from datetime import date

from fastapi import Depends, FastAPI, Query, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

import models  # noqa: F401  (importing registers the tables on Base.metadata)
import schemas
import services
from db import Base, engine, get_db


@asynccontextmanager
async def lifespan(app: FastAPI):

    """On startup, create any missing tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title="Corporate Event Management API",
    description="Internal event system for Acme Corp.",
    version="1.0.0",
    lifespan=lifespan,
)


# ----------------------------------------------------------- error handlers
@app.exception_handler(services.NotFoundError)

async def not_found_handler(request: Request, exc: services.NotFoundError):
    """Any 'does not exist' error from the service layer becomes HTTP 404."""
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})


@app.exception_handler(services.ConflictError)
async def conflict_handler(request: Request, exc: services.ConflictError):
    """Duplicate registration / full event / bad capacity become HTTP 409."""
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)})


class Pagination:
    """Shared dependency: the skip/limit query parameters used by list endpoints."""

    def __init__(
        self,

        skip: int = Query(0, ge=0, description="Number of records to skip"),
        limit: int = Query(10, ge=1, le=100, description="Maximum records to return (1-100)"),
    ):
        self.skip = skip
        self.limit = limit


# Reusable response docs shown in Swagger
NOT_FOUND = {404: {"description": "Resource not found"}}
CONFLICT = {409: {"description": "Conflict with current state"}}


# ------------------------------------------------------------------- events
@app.post("/events", response_model=schemas.EventResponse,
          status_code=status.HTTP_201_CREATED, tags=["Events"], summary="Create an event")
async def create_event(data: schemas.EventCreate, db: AsyncSession = Depends(get_db)):

    """Create a new event."""
    return await services.create_event(db, data)


@app.get("/events", response_model=list[schemas.EventResponse],
         tags=["Events"], summary="List events (paginated, searchable)")
async def list_events(
    page: Pagination = Depends(),
    title: str | None = Query(None, description="Case-insensitive part of the title", examples=["python"]),
    event_date: date | None = Query(None, alias="date", description="Only events on this day (YYYY-MM-DD)", examples=["2026-11-20"]),
    db: AsyncSession = Depends(get_db),
):
    """Return events soonest first. Use skip/limit to page, title/date to filter."""
    return await services.list_events(db, page.skip, page.limit, title, event_date)



@app.get("/events/{event_id}", response_model=schemas.EventResponse,
         tags=["Events"], summary="Get one event", responses=NOT_FOUND)
async def get_event(event_id: int, db: AsyncSession = Depends(get_db)):
    """Return a single event by id."""
    return await services.get_event(db, event_id)


@app.put("/events/{event_id}", response_model=schemas.EventResponse,
         tags=["Events"], summary="Update an event", responses={**NOT_FOUND, **CONFLICT})
async def update_event(event_id: int, data: schemas.EventUpdate,
                       db: AsyncSession = Depends(get_db)):
    """Replace an existing event's details."""
    return await services.update_event(db, event_id, data)


@app.delete("/events/{event_id}", status_code=status.HTTP_204_NO_CONTENT,

            tags=["Events"], summary="Delete an event", responses=NOT_FOUND)
async def delete_event(event_id: int, db: AsyncSession = Depends(get_db)):
    """Delete an event and its registrations."""
    await services.delete_event(db, event_id)


# ------------------------------------------------------------ registrations
@app.post("/events/{event_id}/registrations", response_model=schemas.RegistrationResponse,
          status_code=status.HTTP_201_CREATED, tags=["Registrations"],
          summary="Register for an event", responses={**NOT_FOUND, **CONFLICT})
async def register(event_id: int, data: schemas.RegistrationCreate,
                   db: AsyncSession = Depends(get_db)):
    """Register an employee. 404 if no such event; 409 if duplicate or event is full."""
    return await services.register_for_event(db, event_id, data)



@app.get("/events/{event_id}/registrations", response_model=list[schemas.RegistrationResponse],
         tags=["Registrations"], summary="List an event's registrations", responses=NOT_FOUND)
async def list_registrations(event_id: int, page: Pagination = Depends(),
                             db: AsyncSession = Depends(get_db)):
    """Return everyone registered for the event (paginated)."""
    return await services.list_registrations(db, event_id, page.skip, page.limit)


@app.delete("/registrations/{registration_id}", status_code=status.HTTP_204_NO_CONTENT,
            tags=["Registrations"], summary="Cancel a registration", responses=NOT_FOUND)
async def cancel_registration(registration_id: int, db: AsyncSession = Depends(get_db)):
    """Cancel a registration by its id."""
    await services.cancel_registration(db, registration_id)