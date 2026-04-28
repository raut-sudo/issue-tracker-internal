"""
Tests for user profile API routes (GET/PATCH /me, PUT /me/password).
"""

import pytest

from app.core.security import create_access_token


def _auth_headers(user_id: int) -> dict:
    """Build an Authorization header with a valid JWT for the given user."""
    token = create_access_token(subject=str(user_id))
    return {"Authorization": f"Bearer {token}"}


class TestGetMe:
    @pytest.mark.asyncio
    async def test_get_me_success(self, client, seed_user):
        headers = _auth_headers(seed_user.id)
        resp = await client.get("/api/v1/users/me", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == seed_user.id
        assert data["name"] == seed_user.name

    @pytest.mark.asyncio
    async def test_get_me_no_auth(self, client):
        resp = await client.get("/api/v1/users/me")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_get_me_invalid_token(self, client):
        resp = await client.get("/api/v1/users/me", headers={"Authorization": "Bearer invalid"})
        assert resp.status_code == 401


class TestPatchMe:
    @pytest.mark.asyncio
    async def test_update_email(self, client, seed_user):
        headers = _auth_headers(seed_user.id)
        resp = await client.patch(
            "/api/v1/users/me", json={"email": "updated@test.com"}, headers=headers
        )
        assert resp.status_code == 200
        assert resp.json()["email"] == "updated@test.com"

    @pytest.mark.asyncio
    async def test_update_no_auth(self, client):
        resp = await client.patch("/api/v1/users/me", json={"email": "x@test.com"})
        assert resp.status_code == 401


class TestChangePassword:
    @pytest.mark.asyncio
    async def test_change_password_success(self, client, seed_user):
        headers = _auth_headers(seed_user.id)
        resp = await client.put(
            "/api/v1/users/me/password",
            json={
                "current_password": "Test@1234",
                "new_password": "NewPass@99",
            },
            headers=headers,
        )
        assert resp.status_code == 200
        assert "changed" in resp.json()["message"].lower()

    @pytest.mark.asyncio
    async def test_change_password_wrong_current(self, client, seed_user):
        headers = _auth_headers(seed_user.id)
        resp = await client.put(
            "/api/v1/users/me/password",
            json={
                "current_password": "WrongOne",
                "new_password": "NewPass@99",
            },
            headers=headers,
        )
        assert resp.status_code == 400

    @pytest.mark.asyncio
    async def test_change_password_no_auth(self, client):
        resp = await client.put(
            "/api/v1/users/me/password",
            json={
                "current_password": "x",
                "new_password": "NewPass@99",
            },
        )
        assert resp.status_code == 401
