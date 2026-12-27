"""Pydantic v2 schemas for request validation and API responses.

Provides separate schemas for Create, Update, and Response payloads, with
field constraints, custom validators, and OpenAPI/Swagger examples.
"""

from datetime import date as DateType, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# ---------------------------------------------------------------------------
# Authentication / User Schemas
# ---------------------------------------------------------------------------


class UserCreate(BaseModel):
    """Schema for registering a new user account."""

    full_name: str = Field(..., min_length=2, max_length=120, examples=["Ayesha Khan"])
    email: EmailStr = Field(..., examples=["ayesha.khan@acmecorp.com"])
    password: str = Field(..., min_length=6, max_length=128, examples=["SecurePass123"])

    @field_validator("full_name")
    @classmethod
    def name_must_not_be_blank(cls, value: str) -> str:
        """Reject whitespace-only full names."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Full name cannot be empty or whitespace only.")
        return cleaned


class UserResponse(BaseModel):
    """Public user response schema (never exposes hashed password)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT access token response returned after login."""

    access_token: str = Field(..., examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."])
    token_type: str = Field(default="bearer", examples=["bearer"])


# ---------------------------------------------------------------------------
# Event Schemas
# ---------------------------------------------------------------------------


class EventBase(BaseModel):
    """Shared validation fields for corporate events."""

    title: str = Field(
        ...,
        min_length=1,
        max_length=200,
        examples=["Python & FastAPI Workshop"],
        description="Title of the corporate event (cannot be empty).",
    )
    description: str = Field(
        ...,
        min_length=1,
        examples=["Hands-on internal training session covering async FastAPI."],
        description="Detailed description of the event.",
    )
    date: DateType = Field(
        ...,
        examples=["2026-11-20"],
        description="Event date in YYYY-MM-DD format.",
    )
    location: str = Field(
        ...,
        min_length=1,
        max_length=200,
        examples=["Acme HQ - Conference Room B"],
        description="Physical room or virtual meeting location.",
    )
    max_capacity: int = Field(
        ...,
        gt=0,
        le=10000,
        examples=[50],
        description="Maximum number of attendees allowed (must be greater than 0).",
    )

    @field_validator("title", "description", "location")
    @classmethod
    def text_fields_not_blank(cls, value: str) -> str:
        """Ensure required text fields are not composed solely of spaces."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace only.")
        return cleaned


class EventCreate(EventBase):
    """Schema for creating a new event (POST /events)."""


class EventUpdate(BaseModel):
    """Schema for updating an existing event (PUT /events/{id}).

    All fields are optional so callers can update one or more fields,
    while any provided field is strictly validated.
    """

    title: Optional[str] = Field(None, min_length=1, max_length=200, examples=["Updated Workshop Title"])
    description: Optional[str] = Field(None, min_length=1, examples=["Updated event description."])
    date: Optional[DateType] = Field(None, examples=["2026-11-25"])
    location: Optional[str] = Field(None, min_length=1, max_length=200, examples=["Main Auditorium"])
    max_capacity: Optional[int] = Field(None, gt=0, le=10000, examples=[75])

    @field_validator("title", "description", "location")
    @classmethod
    def optional_text_not_blank(cls, value: Optional[str]) -> Optional[str]:
        """Reject whitespace-only strings if provided."""
        if value is None:
            return value
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace only.")
        return cleaned


class EventResponse(EventBase):
    """Response schema returned for event endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Registration Schemas
# ---------------------------------------------------------------------------


class RegistrationCreate(BaseModel):
    """Schema for registering an employee for an event."""

    attendee_name: str = Field(
        ...,
        min_length=1,
        max_length=120,
        examples=["Ali Ahmed"],
        description="Full name of the employee registering.",
    )
    attendee_email: EmailStr = Field(
        ...,
        examples=["ali.ahmed@acmecorp.com"],
        description="Work email address (used to prevent duplicate registrations).",
    )

    @field_validator("attendee_name")
    @classmethod
    def attendee_name_not_blank(cls, value: str) -> str:
        """Ensure attendee name is not whitespace only."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Attendee name cannot be empty or whitespace only.")
        return cleaned


class RegistrationResponse(BaseModel):
    """Response schema returned for event registration endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    attendee_name: str
    attendee_email: EmailStr
    registered_at: datetime


class MessageResponse(BaseModel):
    """Standard error or informational message schema."""

    detail: str
