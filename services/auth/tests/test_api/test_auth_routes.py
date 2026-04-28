"""
Tests for auth API routes (signup, login, refresh, logout).
"""

import pytest

from app.utils.constants import REFRESH_TOKEN_COOKIE


class TestSignup:
    @pytest.mark.asyncio
    async def test_signup_success(self, client):
        resp = await client.post(
            "/api/v1/auth/signup",
            json={
                "name": "New User",
                "email": "new@test.com",
                "password": "Strong@123",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["user"]["name"] == "New User"
        assert data["access_token"]
        assert data["refresh_token"]
        assert REFRESH_TOKEN_COOKIE in resp.cookies

    @pytest.mark.asyncio
    async def test_signup_name_gets_title_cased(self, client):
        resp = await client.post(
            "/api/v1/auth/signup",
            json={
                "name": "john doe",
                "email": "jd@test.com",
                "password": "Strong@123",
            },
        )
        assert resp.status_code == 201
        assert resp.json()["user"]["name"] == "John Doe"

    @pytest.mark.asyncio
    async def test_signup_duplicate_name_gets_suffix(self, client):
        await client.post(
            "/api/v1/auth/signup",
            json={"name": "John Doe", "email": "jd1@test.com", "password": "Strong@123"},
        )
        resp = await client.post(
            "/api/v1/auth/signup",
            json={"name": "John Doe", "email": "jd2@test.com", "password": "Strong@123"},
        )
        assert resp.status_code == 201
        assert resp.json()["user"]["name"] == "John Doe 1"

    @pytest.mark.asyncio
    async def test_signup_duplicate_email(self, client, seed_user):
        resp = await client.post(
            "/api/v1/auth/signup",
            json={
                "name": "Another",
                "email": seed_user.email,
                "password": "Strong@123",
            },
        )
        assert resp.status_code == 409

    @pytest.mark.asyncio
    async def test_signup_validation_short_password(self, client):
        resp = await client.post(
            "/api/v1/auth/signup",
            json={
                "name": "Valid Name",
                "email": "v@test.com",
                "password": "short",
            },
        )
        assert resp.status_code == 422


class TestLogin:
    @pytest.mark.asyncio
    async def test_login_success(self, client, seed_user):
        resp = await client.post(
            "/api/v1/auth/login",
            json={
                "email": seed_user.email,
                "password": "Test@1234",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["user"]["id"] == seed_user.id
        assert data["access_token"]
        assert data["refresh_token"]
        assert REFRESH_TOKEN_COOKIE in resp.cookies

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, client, seed_user):
        resp = await client.post(
            "/api/v1/auth/login",
            json={
                "email": seed_user.email,
                "password": "WrongOne",
            },
        )
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_login_unknown_email(self, client):
        resp = await client.post(
            "/api/v1/auth/login",
            json={
                "email": "ghost@test.com",
                "password": "anything",
            },
        )
        assert resp.status_code == 401


class TestRefresh:
    @pytest.mark.asyncio
    async def test_refresh_via_body(self, client, seed_user):
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"email": seed_user.email, "password": "Test@1234"},
        )
        refresh_token = login_resp.json().get("refresh_token")
        resp = await client.post("/api/v1/auth/refresh")
        if resp.status_code == 401 and refresh_token:
            resp = await client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": refresh_token},
            )
        assert resp.status_code == 200
        assert resp.json()["access_token"]

    @pytest.mark.asyncio
    async def test_refresh_no_token(self, client):
        resp = await client.post("/api/v1/auth/refresh")
        assert resp.status_code == 401


class TestLogout:
    @pytest.mark.asyncio
    async def test_logout_success(self, client, seed_user):
        await client.post(
            "/api/v1/auth/login",
            json={"email": seed_user.email, "password": "Test@1234"},
        )
        resp = await client.post("/api/v1/auth/logout")
        assert resp.status_code == 200
        assert resp.json()["message"] == "Logged out successfully"

    @pytest.mark.asyncio
    async def test_logout_without_token(self, client):
        resp = await client.post("/api/v1/auth/logout")
        assert resp.status_code == 200


class TestLogoutAll:
    @pytest.mark.asyncio
    async def test_logout_all_requires_auth(self, client):
        resp = await client.post("/api/v1/auth/logout-all")
        assert resp.status_code in (401, 403)

    @pytest.mark.asyncio
    async def test_logout_all_success(self, client, seed_user):
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"email": seed_user.email, "password": "Test@1234"},
        )
        token = login_resp.json()["access_token"]
        resp = await client.post(
            "/api/v1/auth/logout-all",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        assert "session" in resp.json()["message"].lower()
