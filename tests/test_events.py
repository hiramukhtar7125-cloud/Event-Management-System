"""Unit and integration tests for Event CRUD, pagination, search, and validation."""

import pytest
from httpx import AsyncClient


SAMPLE_EVENT = {
    "title": "Python & FastAPI Workshop",
    "description": "Learn async FastAPI and SQLAlchemy 2.0.",
    "date": "2026-11-20",
    "location": "Conference Room B",
    "max_capacity": 25,
}


@pytest.mark.asyncio
async def test_event_crud_lifecycle(async_client: AsyncClient, auth_headers: dict):
    """Test create, list, get by ID, update, and delete event endpoints."""
    # Create (201)
    create_resp = await async_client.post("/events", json=SAMPLE_EVENT, headers=auth_headers)
    assert create_resp.status_code == 201
    event_id = create_resp.json()["id"]

    # List public (200)
    list_resp = await async_client.get("/events")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    # Get one (200)
    get_resp = await async_client.get(f"/events/{event_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["title"] == SAMPLE_EVENT["title"]

    # Update (200)
    update_resp = await async_client.put(
        f"/events/{event_id}",
        json={"title": "Updated FastAPI Workshop", "max_capacity": 40},
        headers=auth_headers,
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["title"] == "Updated FastAPI Workshop"
    assert update_resp.json()["max_capacity"] == 40

    # Delete (204)
    delete_resp = await async_client.delete(f"/events/{event_id}", headers=auth_headers)
    assert delete_resp.status_code == 204

    # Verify deleted (404)
    missing_resp = await async_client.get(f"/events/{event_id}")
    assert missing_resp.status_code == 404


@pytest.mark.asyncio
async def test_pagination_and_filtering(async_client: AsyncClient, auth_headers: dict):
    """Test skip/limit pagination plus title and date filters."""
    await async_client.post("/events", json={**SAMPLE_EVENT, "title": "Python Basics", "date": "2026-11-20"}, headers=auth_headers)
    await async_client.post("/events", json={**SAMPLE_EVENT, "title": "Docker Bootcamp", "date": "2026-11-21"}, headers=auth_headers)
    await async_client.post("/events", json={**SAMPLE_EVENT, "title": "Advanced Python", "date": "2026-11-22"}, headers=auth_headers)

    # Pagination
    paged = await async_client.get("/events?skip=1&limit=1")
    assert paged.status_code == 200
    assert len(paged.json()) == 1

    # Title filter (case-insensitive)
    by_title = await async_client.get("/events?title=python")
    assert by_title.status_code == 200
    assert len(by_title.json()) == 2

    # Date filter
    by_date = await async_client.get("/events?date=2026-11-21")
    assert by_date.status_code == 200
    assert len(by_date.json()) == 1
    assert by_date.json()[0]["title"] == "Docker Bootcamp"


@pytest.mark.asyncio
async def test_invalid_event_validation_returns_422(async_client: AsyncClient, auth_headers: dict):
    """Empty title or zero/negative capacity must be rejected with 422."""
    bad_title = await async_client.post(
        "/events", json={**SAMPLE_EVENT, "title": "   "}, headers=auth_headers
    )
    assert bad_title.status_code == 422

    bad_capacity = await async_client.post(
        "/events", json={**SAMPLE_EVENT, "max_capacity": 0}, headers=auth_headers
    )
    assert bad_capacity.status_code == 422
