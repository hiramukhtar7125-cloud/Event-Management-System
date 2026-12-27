"""Business logic and async database operations layer.

All database queries, validation checks, and HTTP error handling for
users, events, and registrations live here so that route handlers in
main.py remain thin and easy to read.
"""

from datetime import date
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from auth import create_access_token, hash_password, verify_password
from models import Event, Registration, User
from schemas import EventCreate, EventUpdate, RegistrationCreate, UserCreate


# ---------------------------------------------------------------------------
# User & Auth Services
# ---------------------------------------------------------------------------


async def register_user(db: AsyncSession, payload: UserCreate) -> User:
    """Create a new user account with a hashed password.

    Raises 409 Conflict if the email address is already registered.
    """
    existing = await db.execute(select(User).where(User.email == payload.email))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A user with email '{payload.email}' already exists.",
        )

    user = User(
        full_name=payload.full_name,
        email=payload.email,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def authenticate_user(db: AsyncSession, email: str, password: str) -> str:
    """Verify user credentials and return a signed JWT access token.

    Raises 401 Unauthorized if the email or password is incorrect.
    """
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if user is None or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return create_access_token(data={"sub": user.email})


# ---------------------------------------------------------------------------
# Event Services (CRUD + Pagination + Search/Filtering)
# ---------------------------------------------------------------------------


async def create_event(
    db: AsyncSession, payload: EventCreate, current_user: User
) -> Event:
    """Create and persist a new corporate event."""
    event = Event(
        title=payload.title,
        description=payload.description,
        date=payload.date,
        location=payload.location,
        max_capacity=payload.max_capacity,
        created_by=current_user.id,
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return event


async def list_events(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 10,
    title: Optional[str] = None,
    event_date: Optional[date] = None,
) -> List[Event]:
    """Retrieve events with optional pagination, title search, and date filter.

    - title: case-insensitive partial match (e.g. ?title=Python)
    - event_date: exact date match (e.g. ?date=2026-11-20)
    - skip / limit: pagination controls
    """
    stmt = select(Event)

    if title:
        stmt = stmt.where(Event.title.ilike(f"%{title.strip()}%"))
    if event_date:
        stmt = stmt.where(Event.date == event_date)

    stmt = stmt.order_by(Event.date.asc(), Event.id.asc()).offset(skip).limit(limit)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_event_by_id(db: AsyncSession, event_id: int) -> Event:
    """Retrieve a single event by its ID.

    Raises 404 Not Found if the event does not exist.
    """
    result = await db.execute(select(Event).where(Event.id == event_id))
    event = result.scalar_one_or_none()
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event with ID {event_id} not found.",
        )
    return event


async def update_event(
    db: AsyncSession, event_id: int, payload: EventUpdate
) -> Event:
    """Update fields on an existing event.

    Raises 404 Not Found if the event does not exist.
    Raises 409 Conflict if reducing max_capacity below current registration count.
    """
    event = await get_event_by_id(db, event_id)
    update_data = payload.model_dump(exclude_unset=True)

    # Prevent shrinking max_capacity below the number of already-registered attendees
    if "max_capacity" in update_data and update_data["max_capacity"] is not None:
        count_result = await db.execute(
            select(func.count(Registration.id)).where(Registration.event_id == event_id)
        )
        current_count = count_result.scalar_one()
        if update_data["max_capacity"] < current_count:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Cannot reduce max_capacity to {update_data['max_capacity']}; "
                    f"there are already {current_count} registrations."
                ),
            )

    for field, value in update_data.items():
        setattr(event, field, value)

    await db.commit()
    await db.refresh(event)
    return event


async def delete_event(db: AsyncSession, event_id: int) -> None:
    """Delete an event and its associated registrations.

    Raises 404 Not Found if the event does not exist.
    """
    event = await get_event_by_id(db, event_id)
    await db.delete(event)
    await db.commit()


# ---------------------------------------------------------------------------
# Registration Services (Business Rules Enforced Here)
# ---------------------------------------------------------------------------


async def register_for_event(
    db: AsyncSession, event_id: int, payload: RegistrationCreate
) -> Registration:
    """Register an employee for an event.

    Enforces all three mandatory business rules:
    1. Event must exist (otherwise 404 Not Found).
    2. Employee cannot register for the same event twice (otherwise 409 Conflict).
    3. Event cannot exceed max_capacity (otherwise 409 Conflict).
    """
    # Rule 1: Event must exist
    event = await get_event_by_id(db, event_id)

    # Normalize email for consistent duplicate checking
    normalized_email = str(payload.attendee_email).lower()

    # Rule 2: Prevent duplicate registration
    duplicate_check = await db.execute(
        select(Registration).where(
            Registration.event_id == event_id,
            func.lower(Registration.attendee_email) == normalized_email,
        )
    )
    if duplicate_check.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Attendee '{normalized_email}' is already registered "
                f"for event ID {event_id}."
            ),
        )

    # Rule 3: Enforce event capacity limit
    count_result = await db.execute(
        select(func.count(Registration.id)).where(Registration.event_id == event_id)
    )
    current_count = count_result.scalar_one()
    if current_count >= event.max_capacity:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Event ID {event_id} has reached its maximum capacity "
                f"of {event.max_capacity} attendees."
            ),
        )

    registration = Registration(
        event_id=event_id,
        attendee_name=payload.attendee_name,
        attendee_email=normalized_email,
    )
    db.add(registration)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate registration detected.",
        )

    await db.refresh(registration)
    return registration


async def list_event_registrations(
    db: AsyncSession,
    event_id: int,
    skip: int = 0,
    limit: int = 50,
) -> List[Registration]:
    """List registrations for a given event with pagination.

    Raises 404 Not Found if the event does not exist.
    """
    # Ensure event exists before returning registrations
    await get_event_by_id(db, event_id)

    stmt = (
        select(Registration)
        .where(Registration.event_id == event_id)
        .order_by(Registration.registered_at.asc(), Registration.id.asc())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def cancel_registration(db: AsyncSession, registration_id: int) -> None:
    """Cancel (delete) a registration by its ID.

    Raises 404 Not Found if the registration does not exist.
    """
    result = await db.execute(
        select(Registration).where(Registration.id == registration_id)
    )
    registration = result.scalar_one_or_none()
    if registration is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Registration with ID {registration_id} not found.",
        )

    await db.delete(registration)
    await db.commit()
