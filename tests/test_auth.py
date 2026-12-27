"""Unit and integration tests for JWT authentication."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_and_login_success(async_client: AsyncClient):
    """Registering a user and logging in returns a valid Bearer JWT."""
    reg = await async_client.post(
        "/auth/register",
        json={
            "full_name": "Sara Ali",
            "email": "sara@acmecorp.com",
            "password": "StrongPassword1",
        },
    )
    assert reg.status_code == 201
    assert reg.json()["email"] == "sara@acmecorp.com"
    assert "hashed_password" not in reg.json()

    login = await async_client.post(
        "/auth/login",
        data={"username": "sara@acmecorp.com", "password": "StrongPassword1"},
    )
    assert login.status_code == 200
    body = login.json()
    assert body["token_type"] == "bearer"
    assert len(body["access_token"]) > 20


@pytest.mark.asyncio
async def test_duplicate_user_registration_rejected(async_client: AsyncClient):
    """Registering the same email twice returns 409 Conflict."""
    payload = {
        "full_name": "Sara Ali",
        "email": "sara@acmecorp.com",
        "password": "StrongPassword1",
    }
    first = await async_client.post("/auth/register", json=payload)
    second = await async_client.post("/auth/register", json=payload)
    assert first.status_code == 201
    assert second.status_code == 409


@pytest.mark.asyncio
async def test_protected_endpoint_without_token_returns_401(async_client: AsyncClient):
    """Creating an event without a JWT token returns 401 Unauthorized."""
    resp = await async_client.post(
        "/events",
        json={
            "title": "Unauthorized Event",
            "description": "Should fail",
            "date": "2026-11-20",
            "location": "Room A",
            "max_capacity": 10,
        },
    )
    assert resp.status_code == 401
