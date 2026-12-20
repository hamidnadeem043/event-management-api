# AI Usage Documentation

## Tools and models

- **Tool:** Claude (Anthropic), used through the Claude app in a coding/agent session
- **Model:** Claude Sonnet 5.5 (configured model ID `claude-sonnet-5-5`; the serving
  model can differ from the configured one)
- **Plan:** free plan
- **Configuration:** default settings. No custom system prompt, no special temperature
  or other parameters were set by me.
- **Other tools:** Swagger UI for manual testing, pytest for automated tests, Neon
  (hosted PostgreSQL), Git and GitHub.

## How AI was used

I asked Claude to act as a senior developer and teach me each step of the assignment
while we built it. For every step, the assistant explained the concept first, then gave
the code. I created the files, ran the server, tested every endpoint myself in Swagger
UI, ran the pytest suite, and made the Git commits and merges.

| Step | Branch | What the assistant taught and provided |
|---|---|---|
| 1 | `main` | Project setup, virtual environment, `.env` and `.gitignore`, async engine and sessions (`db.py`), SQLAlchemy models, choosing a hosted PostgreSQL (Neon) |
| 2 | `feature/event-crud` | Pydantic schemas and validation, service layer, FastAPI routes, status codes, custom exceptions mapped to HTTP errors |
| 3 | `feature/registrations` | Registration schemas, duplicate / capacity / not-found rules, `UniqueConstraint`, row locking with `FOR UPDATE`, 404/409 handlers |
| 4 | `feature/pagination-search` | `skip`/`limit` pagination, case-insensitive title search, date filter, shared `Pagination` dependency |
| 5 | `feature/jwt-auth` | Password hashing with bcrypt, JWT creation and verification, `get_current_user` dependency, protecting routes, 401 handling |
| 6 | `feature/testing` | pytest fixtures, isolated in-memory test database, 52 tests for success and failure cases |
| 7 | `feature/documentation` | README, this document, screenshot checklist, demo video script |

## Problems I ran into and how they were solved

- `psql` was not recognised on Windows. PostgreSQL was not installed, so I switched to
  a hosted Neon database and converted its connection string for the async driver
  (`postgresql+asyncpg://` and `ssl=require`).
- I sent an event body to the registration endpoint and received a `422`; the response
  showed which field was missing, and I corrected the request body.
- Two filter tests returned `[]` because a leftover `skip=5` value skipped past the
  matching rows. Resetting `skip` to 0 returned the correct results.
- Swagger UI blocked `limit=0` in the browser before sending it, so I tested the real
  `422` by calling the URL directly.
- I pasted file contents into the terminal instead of the file, which only produced
  harmless PowerShell errors.

## Key concepts covered (for my demo video)

- Layered architecture: routes call services, services use models, schemas validate
- Async SQLAlchemy engine vs session, and the `get_db` dependency
- Pydantic validation and separate create / update / response schemas
- Business rules enforced both in code and by a database `UniqueConstraint`
- Row locking (`FOR UPDATE`) to avoid two people taking the last seat
- Exception families (`NotFoundError`, `ConflictError`, `AuthenticationError`) mapped to
  404 / 409 / 401 in one place
- Password hashing (one-way) vs encryption, how a signed JWT works, token expiry
- Pagination happens after filtering
- Test isolation with an in-memory database and fixtures

## Prompts used

The full, ordered list of my prompts is in
[docs/chat-history.md](docs/chat-history.md) (section "Prompts"). The assignment PDF
and grading rubric were attached to the first prompt.

## Complete chat history

- **Full conversation (shared link):** https://claude.ai/share/06545c89-a4e2-48df-be9e-f995a50f75d3
- **Prompts and a step-by-step log of the assistant's answers:** [docs/chat-history.md](docs/chat-history.md)
