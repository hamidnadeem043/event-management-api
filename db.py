"""Database connection and session configuration."""
import os

from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

load_dotenv()  # Load variables from the .env file

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set. Copy .env.example to .env")

# The engine manages the pool of connections to PostgreSQL.
engine = create_async_engine(DATABASE_URL, echo=False)


# A factory that creates a new session (a "conversation" with the DB) per request.
# expire_on_commit=False keeps objects readable after commit, which async needs.
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """Parent class for all ORM models."""


async def get_db():
    """FastAPI dependency: give each request its own session, close it afterwards."""
    async with AsyncSessionLocal() as session:
        yield session