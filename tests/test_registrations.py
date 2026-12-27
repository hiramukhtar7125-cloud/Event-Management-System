"""Unit and integration tests for Event Registrations and business rules."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_registration_rules_end_to_end(async_client: AsyncClient, auth_headers: dict):
    """Verify success, duplicate blocking (409), capacity enforcement (409), and cancellation (204)."""
    # Create an event with capacity 1
    ev = await async_client.post(
        "/events",
        json={
            "title": "Executive Roundtable",
            "description": "Small leadership session",
            "date": "2026-12-01",
            "location": "Boardroom",
            "max_capacity": 1,
        },
        headers=auth_headers,
    )
    event_id = ev.json()["id"]

    # 1. Successful registration (201)
    r1 = await async_client.post(
        f"/events/{event_id}/registrations",
        json={"attendee_name": "Ali Ahmed", "attendee_email": "ali@acmecorp.com"},
    )
    assert r1.status_code == 201
    reg_id = r1.json()["id"]

    # 2. Duplicate registration blocked (409)
    dup = await async_client.post(
        f"/events/{event_id}/registrations",
        json={"attendee_name": "Ali Ahmed", "attendee_email": "ali@acmecorp.com"},
    )
    assert dup.status_code == 409

    # 3. Capacity limit enforced (409)
    full = await async_client.post(
        f"/events/{event_id}/registrations",
        json={"attendee_name": "Zainab Malik", "attendee_email": "zainab@acmecorp.com"},
    )
    assert full.status_code == 409

    # 4. List registrations (200)
    listed = await async_client.get(f"/events/{event_id}/registrations")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    # 5. Cancel registration (204)
    cancel = await async_client.delete(f"/registrations/{reg_id}")
    assert cancel.status_code == 204


@pytest.mark.asyncio
async def test_register_for_nonexistent_event_returns_404(async_client: AsyncClient):
    """Registering for an event ID that does not exist returns 404 Not Found."""
    resp = await async_client.post(
        "/events/9999/registrations",
        json={"attendee_name": "Ghost User", "attendee_email": "ghost@acmecorp.com"},
    )
    assert resp.status_code == 404
