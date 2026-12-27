# Acme Corp — Corporate Event Management API

A production-structured REST API built with **FastAPI**, **PostgreSQL**, and **SQLAlchemy 2.0 (async)** for managing Acme Corp's internal corporate events and employee registrations.

## Features

### Mandatory Features
- **Full Event CRUD**: `POST`, `GET` (all & by ID), `PUT`, `DELETE /events`
- **Event Registrations**: Register employees, list registrations, and cancel registrations
- **Business Rules**:
  - Duplicate registrations blocked (`409 Conflict`)
  - Event capacity limits enforced (`409 Conflict`)
  - Registering for non-existent events rejected (`404 Not Found`)
- **Pydantic v2 Validation**: Non-empty title/text checks, valid dates, `max_capacity > 0`, email validation
- **OpenAPI / Swagger Docs**: Interactive docs at `http://127.0.0.1:8000/docs`

### Bonus Features
- **Pagination**: `skip` and `limit` query params on list endpoints (`GET /events?skip=0&limit=10`)
- **Search & Filtering**: Case-insensitive title search (`?title=Python`) and date filter (`?date=2026-11-20`)
- **JWT Authentication**: Password hashing with `bcrypt`, login token flow, protected create/update/delete event routes (`401 Unauthorized` without token)
- **Async SQLAlchemy 2.0**: End-to-end `async`/`await` with `AsyncEngine` and `AsyncSession`
- **Automated Tests**: `pytest` + `pytest-asyncio` + `httpx` covering happy paths and error cases

## Project Structure

```text
corporate_event_management_api/
├── db.py                  # Async PostgreSQL engine & session setup
├── models.py              # SQLAlchemy 2.0 ORM models (User, Event, Registration)
├── schemas.py             # Pydantic v2 request/response validation schemas
├── auth.py                # bcrypt password hashing & JWT utilities
├── services.py            # Business logic & database operations
├── main.py                # FastAPI entry point & thin route handlers
├── requirements.txt       # Python dependencies
├── .env.example           # Example environment variables
├── .gitignore             # Git ignore rules
├── tests/                 # Automated pytest test suite
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_events.py
│   └── test_registrations.py
├── screenshots/           # Place your Swagger UI screenshots here
├── AI_USAGE.md            # Transparent AI usage documentation
├── DEMO_VIDEO_SCRIPT.md   # Step-by-step demo video script
├── GITHUB_GUIDE.md        # Beginner-friendly Git & GitHub upload commands
└── FINAL_SUBMISSION_GUIDE.pdf
```

## Setup & Installation

1. **Create and activate a virtual environment**
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # macOS / Linux:
   source venv/bin/activate
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   Copy `.env.example` to `.env` and update `DATABASE_URL` with your PostgreSQL credentials:
   ```bash
   cp .env.example .env
   ```

4. **Create the PostgreSQL database**
   ```sql
   CREATE DATABASE event_management_db;
   ```
   Tables are created automatically when the app starts (`init_db()` in `db.py`).

5. **Run the server**
   ```bash
   uvicorn main:app --reload
   ```
   Open Swagger UI at: **http://127.0.0.1:8000/docs**

## Running Tests

```bash
pytest -v
```
