"""FastAPI application entry point for Acme Corp's Corporate Event Management API.

All routes in this module are intentionally thin: they validate HTTP input
using Pydantic schemas, enforce auth dependencies where required, and
delegate all business logic to services.py.
"""

from contextlib import asynccontextmanager
from datetime import date
from typing import List, Optional

from fastapi import Depends, FastAPI, Query, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

import services
from auth import get_current_user
from db import get_db, init_db
from models import User
from schemas import (
    EventCreate,
    EventResponse,
    EventUpdate,
    MessageResponse,
    RegistrationCreate,
    RegistrationResponse,
    TokenResponse,
    UserCreate,
    UserResponse,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database tables on application startup."""
    await init_db()
    yield


app = FastAPI(
    title="Acme Corp — Corporate Event Management API",
    description=(
        "REST API for managing Acme Corp's internal corporate events, "
        "employee registrations, pagination, search/filtering, and JWT authentication."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


# ---------------------------------------------------------------------------
# Health Check
# ---------------------------------------------------------------------------


@app.get("/", tags=["Health"], summary="API Health Check")
async def root() -> dict:
    """Confirm the API is running and link to Swagger documentation."""
    return {
        "message": "Acme Corp Corporate Event Management API is running.",
        "docs_url": "/docs",
    }


# ---------------------------------------------------------------------------
# Authentication Endpoints (Bonus Feature: JWT Auth)
# ---------------------------------------------------------------------------


@app.post(
    "/auth/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Authentication"],
    summary="Register a new user account",
    responses={409: {"model": MessageResponse, "description": "Email already registered"}},
)
async def register_user(
    payload: UserCreate,
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Create a user account that can log in to manage events."""
    return await services.register_user(db, payload)


@app.post(
    "/auth/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    tags=["Authentication"],
    summary="Log in and obtain a JWT access token",
    responses={401: {"model": MessageResponse, "description": "Incorrect email or password"}},
)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Authenticate using email (as username) and password to receive a Bearer JWT."""
    token = await services.authenticate_user(db, form_data.username, form_data.password)
    return TokenResponse(access_token=token, token_type="bearer")


# ---------------------------------------------------------------------------
# Event Endpoints (Mandatory CRUD + Bonus Pagination/Search/Filtering/JWT)
# ---------------------------------------------------------------------------


@app.post(
    "/events",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Events"],
    summary="Create a new corporate event (Auth Required)",
    responses={401: {"model": MessageResponse, "description": "Authentication required"}},
)
async def create_event(
    payload: EventCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EventResponse:
    """Create a new event. Requires a valid Bearer JWT token."""
    return await services.create_event(db, payload, current_user)


@app.get(
    "/events",
    response_model=List[EventResponse],
    status_code=status.HTTP_200_OK,
    tags=["Events"],
    summary="List events with pagination, title search, and date filter",
)
async def list_events(
    skip: int = Query(0, ge=0, description="Number of records to skip for pagination."),
    limit: int = Query(10, ge=1, le=100, description="Maximum number of events to return."),
    title: Optional[str] = Query(None, description="Case-insensitive partial title search."),
    event_date: Optional[date] = Query(
        None, alias="date", description="Filter events by exact date (YYYY-MM-DD)."
    ),
    db: AsyncSession = Depends(get_db),
) -> List[EventResponse]:
    """Retrieve all public events. Supports ?skip=0&limit=10&title=Python&date=2026-11-20."""
    return await services.list_events(
        db=db, skip=skip, limit=limit, title=title, event_date=event_date
    )


@app.get(
    "/events/{event_id}",
    response_model=EventResponse,
    status_code=status.HTTP_200_OK,
    tags=["Events"],
    summary="Retrieve a specific event by ID",
    responses={404: {"model": MessageResponse, "description": "Event not found"}},
)
async def get_event(
    event_id: int,
    db: AsyncSession = Depends(get_db),
) -> EventResponse:
    """Fetch full details for a single event by its ID."""
    return await services.get_event_by_id(db, event_id)


@app.put(
    "/events/{event_id}",
    response_model=EventResponse,
    status_code=status.HTTP_200_OK,
    tags=["Events"],
    summary="Update an existing event (Auth Required)",
    responses={
        401: {"model": MessageResponse, "description": "Authentication required"},
        404: {"model": MessageResponse, "description": "Event not found"},
        409: {"model": MessageResponse, "description": "Capacity conflict"},
    },
)
async def update_event(
    event_id: int,
    payload: EventUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),  # noqa: ARG001
) -> EventResponse:
    """Update one or more fields of an existing event. Requires authentication."""
    return await services.update_event(db, event_id, payload)


@app.delete(
    "/events/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Events"],
    summary="Delete an event (Auth Required)",
    responses={
        401: {"model": MessageResponse, "description": "Authentication required"},
        404: {"model": MessageResponse, "description": "Event not found"},
    },
)
async def delete_event(
    event_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),  # noqa: ARG001
) -> Response:
    """Delete an event and its associated registrations. Requires authentication."""
    await services.delete_event(db, event_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Registration Endpoints (Mandatory Business Rules)
# ---------------------------------------------------------------------------


@app.post(
    "/events/{event_id}/registrations",
    response_model=RegistrationResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Registrations"],
    summary="Register an employee for an event",
    responses={
        404: {"model": MessageResponse, "description": "Event not found"},
        409: {
            "model": MessageResponse,
            "description": "Duplicate registration or event capacity reached",
        },
    },
)
async def register_for_event(
    event_id: int,
    payload: RegistrationCreate,
    db: AsyncSession = Depends(get_db),
) -> RegistrationResponse:
    """Register an attendee for an event, enforcing duplicate and capacity rules."""
    return await services.register_for_event(db, event_id, payload)


@app.get(
    "/events/{event_id}/registrations",
    response_model=List[RegistrationResponse],
    status_code=status.HTTP_200_OK,
    tags=["Registrations"],
    summary="List all registrations for an event",
    responses={404: {"model": MessageResponse, "description": "Event not found"}},
)
async def list_event_registrations(
    event_id: int,
    skip: int = Query(0, ge=0, description="Number of registrations to skip."),
    limit: int = Query(50, ge=1, le=200, description="Maximum registrations to return."),
    db: AsyncSession = Depends(get_db),
) -> List[RegistrationResponse]:
    """Retrieve paginated registrations for a specific event."""
    return await services.list_event_registrations(
        db=db, event_id=event_id, skip=skip, limit=limit
    )


@app.delete(
    "/registrations/{registration_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Registrations"],
    summary="Cancel an event registration",
    responses={404: {"model": MessageResponse, "description": "Registration not found"}},
)
async def cancel_registration(
    registration_id: int,
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Cancel an existing registration by its ID."""
    await services.cancel_registration(db, registration_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
