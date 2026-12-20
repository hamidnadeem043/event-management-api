# Corporate Event Management API

A REST API for Acme Corp's internal event system, built with **FastAPI**, **PostgreSQL**
and **SQLAlchemy 2.0 (async)**. Employees can create and manage events, register for
them, and cancel registrations.

## Features

- Event CRUD (create, list, get, update, delete)
- Event registration with business rules: no duplicate registrations, capacity limit,
  no registration for non-existent events
- Pydantic validation and clear HTTP status codes (200, 201, 204, 401, 404, 409, 422)
- Bonus features: pagination (`skip`/`limit`), search by title and date, JWT
  authentication, fully async database access, pytest test suite

## Tech stack

FastAPI · PostgreSQL · SQLAlchemy 2.0 (async, asyncpg) · Pydantic v2 · PyJWT · bcrypt · pytest

## Project structure

```
├── db.py            Database engine, session factory, get_db dependency
├── models.py        SQLAlchemy tables: Event, Registration, User
├── schemas.py       Pydantic request/response schemas and validation rules
├── services.py      Business logic and all database operations
├── security.py      Password hashing and JWT helpers
├── main.py          API routes and application entry point (thin: calls services)
├── tests/           pytest suite (conftest.py, test_events.py,
│                    test_registrations.py, test_auth.py)
├── pytest.ini       pytest configuration
├── requirements.txt Python dependencies
├── .env.example     Template for environment variables
├── AI_USAGE.md      AI usage documentation
├── docs/            Full chat history with the AI assistant
└── screenshots/     Swagger UI and test screenshots
```

Request flow: `main.py` (route) → `services.py` (logic + DB) → `models.py` (tables).
`schemas.py` validates what comes in and shapes what goes out. Routes contain no
business logic; they only call the service functions.

## Installation

1. Clone the repository and enter the folder:
   ```bash
   git clone https://github.com/hamidnadeem043/event-management-api.git
   cd event-management-api
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   ```
3. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Database configuration

You need a PostgreSQL database. Either install PostgreSQL locally, or use a free hosted
one such as [Neon](https://neon.tech) (this project was developed against Neon).

1. Copy the example environment file:
   ```bash
   cp .env.example .env            # Windows: copy .env.example .env
   ```
2. Edit `.env` and set the variables:
   ```
   DATABASE_URL=postgresql+asyncpg://USER:PASSWORD@HOST:5432/DBNAME
   SECRET_KEY=<a long random string>
   ACCESS_TOKEN_EXPIRE_MINUTES=30
   ```
   - **Local PostgreSQL:** create the database first (`CREATE DATABASE event_management;`),
     then use
     `postgresql+asyncpg://postgres:YOUR_PASSWORD@localhost:5432/event_management`
   - **Neon:** copy the connection string from the dashboard (use the direct connection),
     change the start from `postgresql://` to `postgresql+asyncpg://`, and replace the
     ending `?sslmode=require&channel_binding=require` with `?ssl=require`.
   - **Secret key:** generate one with
     `python -c "import secrets; print(secrets.token_hex(32))"`

The tables (`events`, `registrations`, `users`) are created automatically when the
application starts. Never commit your `.env` file; it is listed in `.gitignore`.

## Running the application

```bash
uvicorn main:app --reload
```

- Swagger UI (interactive documentation): http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## API overview

| Method | Endpoint | Description | Login required |
|---|---|---|---|
| POST | `/auth/register` | Create an account | No |
| POST | `/auth/login` | Log in and receive a JWT access token | No |
| POST | `/events` | Create an event | **Yes** |
| GET | `/events` | List events (`skip`, `limit`, `title`, `date`) | No |
| GET | `/events/{id}` | Get one event | No |
| PUT | `/events/{id}` | Update an event | **Yes** |
| DELETE | `/events/{id}` | Delete an event | **Yes** |
| POST | `/events/{id}/registrations` | Register for an event | No |
| GET | `/events/{id}/registrations` | List an event's registrations | No |
| DELETE | `/registrations/{id}` | Cancel a registration | No |

### Status codes

| Code | Meaning in this API |
|---|---|
| 200 | Successful retrieval or update |
| 201 | Resource created |
| 204 | Successful deletion (no body) |
| 401 | Missing, invalid or expired token; wrong login credentials |
| 404 | Event or registration does not exist |
| 409 | Duplicate registration, event full, username taken, capacity too low |
| 422 | Invalid request data |

### Using authentication

1. `POST /auth/register` with a username and a password (at least 8 characters).
2. In Swagger UI click **Authorize** and enter the username and password.
3. Protected routes (create, update, delete event) now work. Without a valid token they
   return `401`. Viewing events stays public.

### Business rules

- Registering twice with the same email for one event returns `409`
  (emails are compared in lower case).
- Registering for an event that is full returns `409`.
- Registering for a non-existent event returns `404`.
- An event's capacity cannot be lowered below its current number of registrations (`409`).
- Deleting an event also deletes its registrations.

### Pagination and search examples

```
GET /events?skip=0&limit=10
GET /events?title=python
GET /events?date=2026-11-20
GET /events?title=python&date=2026-11-20&skip=0&limit=5
```
`limit` must be between 1 and 100 and `skip` must be 0 or more (otherwise `422`).

## Running the tests

The tests use a temporary in-memory database, so your real database is never touched.

```bash
pip install -r requirements.txt
python -m pytest -v
```

The suite has 52 tests covering event CRUD, validation errors, registrations
(duplicates, capacity, missing events), pagination, filtering and authentication.

## Git workflow

`main` is the stable branch. Each feature was developed on its own branch and merged
into `main`: `feature/event-crud`, `feature/registrations`, `feature/pagination-search`,
`feature/jwt-auth`, `feature/testing` and `feature/documentation`.

## Screenshots

Swagger UI test screenshots are in the `screenshots/` folder.

## AI usage

See [AI_USAGE.md](AI_USAGE.md) and the full chat history in
[docs/chat-history.md](docs/chat-history.md).
