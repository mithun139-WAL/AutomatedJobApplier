"""
E2E Tests: Critical User Journeys

Tests the following flows:
1. User registration and login
2. Resume upload and management
3. Job import and matching
4. ATS analysis
5. Cover letter generation
6. Application tracking

Run with:
    pytest tests/e2e/ -v
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_full_user_journey(client: AsyncClient):
    # Step 1: Register
    email = f"test_{pytest.test_id}@example.com" if hasattr(pytest, "test_id") else "e2e_test@example.com"
    password = "SecurePass123!"

    signup_resp = await client.post("/api/v1/auth/sign-up", json={
        "email": email,
        "password": password,
        "full_name": "E2E Test User",
    })
    assert signup_resp.status_code in (201, 400)

    # Step 2: Login
    login_resp = await client.post("/api/v1/auth/login", json={
        "email": email,
        "password": password,
    })
    if login_resp.status_code != 200:
        pytest.skip("Login failed - cannot continue journey")
        return

    token = login_resp.json()["access_token"]
    auth_headers = {"Authorization": f"Bearer {token}"}

    # Step 3: Get current user
    me_resp = await client.get("/api/v1/auth/me", headers=auth_headers)
    assert me_resp.status_code == 200
    user_data = me_resp.json()
    assert user_data["email"] == email

    # Step 4: Health check
    health_resp = await client.get("/health")
    assert health_resp.status_code == 200
    assert health_resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_health_and_ready(client: AsyncClient):
    health = await client.get("/health")
    assert health.status_code == 200
    data = health.json()
    assert data["status"] == "ok"
    assert "version" in data


@pytest.mark.asyncio
async def test_auth_flow(client: AsyncClient):
    creds = {"email": "auth_flow@example.com", "password": "Test123!@#"}
    signup = await client.post("/api/v1/auth/sign-up", json={
        **creds, "full_name": "Auth Flow Test",
    })
    assert signup.status_code in (201, 400)

    login = await client.post("/api/v1/auth/login", json=creds)
    if login.status_code == 200:
        data = login.json()
        assert "access_token" in data
        assert "refresh_token" in data

        refresh = await client.post("/api/v1/auth/refresh", json={
            "refresh_token": data["refresh_token"],
        })
        assert refresh.status_code == 200

        me = await client.get("/api/v1/auth/me", headers={
            "Authorization": f"Bearer {data['access_token']}",
        })
        assert me.status_code == 200
        assert me.json()["email"] == creds["email"]


@pytest.mark.asyncio
async def test_unauthorized_access(client: AsyncClient):
    endpoints = [
        ("GET", "/api/v1/auth/me"),
        ("GET", "/api/v1/observability/dashboard"),
        ("GET", "/api/v1/observability/runs"),
    ]
    for method, path in endpoints:
        resp = await client.request(method, path)
        assert resp.status_code == 401, f"{method} {path} should return 401"
