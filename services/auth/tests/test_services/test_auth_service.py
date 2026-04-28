"""
Tests for auth service (register, login, refresh, logout, logout_all).
"""

import pytest

from app.core.exceptions import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
)
from app.services import auth as auth_service


class TestRegister:
    @pytest.mark.asyncio
    async def test_register_success(self, db_session):
        user, tokens = await auth_service.register(
            db_session,
            name="New User",
            email="new@test.com",
            password="Strong@123",
        )
        assert user.id is not None
        assert user.name == "New User"
        assert tokens["access_token"]
        assert tokens["refresh_token"]
        assert tokens["token_type"] == "bearer"

    @pytest.mark.asyncio
    async def test_register_title_cases_name(self, db_session):
        user, _ = await auth_service.register(
            db_session,
            name="john doe",
            email="jd@test.com",
            password="Strong@123",
        )
        assert user.name == "John Doe"

    @pytest.mark.asyncio
    async def test_register_duplicate_name_gets_suffix(self, db_session):
        user1, _ = await auth_service.register(
            db_session, name="John Doe", email="jd1@test.com", password="Strong@123"
        )
        user2, _ = await auth_service.register(
            db_session, name="John Doe", email="jd2@test.com", password="Strong@123"
        )
        assert user1.name == "John Doe"
        assert user2.name == "John Doe 1"

    @pytest.mark.asyncio
    async def test_register_duplicate_email(self, db_session, seed_user):
        with pytest.raises(EmailAlreadyRegisteredError):
            await auth_service.register(
                db_session,
                name="Unique Name",
                email=seed_user.email,
                password="Strong@123",
            )


class TestLogin:
    @pytest.mark.asyncio
    async def test_login_success(self, db_session, seed_user):
        user, tokens = await auth_service.login(
            db_session, email=seed_user.email, password="Test@1234"
        )
        assert user.id == seed_user.id
        assert tokens["access_token"]

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, db_session, seed_user):
        with pytest.raises(InvalidCredentialsError):
            await auth_service.login(db_session, email=seed_user.email, password="WrongPass")

    @pytest.mark.asyncio
    async def test_login_unknown_email(self, db_session):
        with pytest.raises(InvalidCredentialsError):
            await auth_service.login(db_session, email="ghost@test.com", password="anything")


class TestRefreshTokens:
    @pytest.mark.asyncio
    async def test_refresh_success(self, db_session, seed_user):
        _, tokens = await auth_service.login(
            db_session, email=seed_user.email, password="Test@1234"
        )
        new_tokens = await auth_service.refresh_tokens(
            db_session, refresh_token=tokens["refresh_token"]
        )
        assert new_tokens["access_token"]
        assert new_tokens["refresh_token"] != tokens["refresh_token"]

    @pytest.mark.asyncio
    async def test_refresh_revokes_old_token(self, db_session, seed_user):
        _, tokens = await auth_service.login(
            db_session, email=seed_user.email, password="Test@1234"
        )
        await auth_service.refresh_tokens(db_session, refresh_token=tokens["refresh_token"])
        # Reusing the old token must fail
        with pytest.raises(InvalidRefreshTokenError):
            await auth_service.refresh_tokens(db_session, refresh_token=tokens["refresh_token"])

    @pytest.mark.asyncio
    async def test_refresh_invalid_token(self, db_session):
        with pytest.raises(InvalidRefreshTokenError):
            await auth_service.refresh_tokens(db_session, refresh_token="invalidtoken")


class TestLogout:
    @pytest.mark.asyncio
    async def test_logout_revokes_token(self, db_session, seed_user):
        _, tokens = await auth_service.login(
            db_session, email=seed_user.email, password="Test@1234"
        )
        await auth_service.logout(db_session, refresh_token=tokens["refresh_token"])
        # Attempting refresh after logout must fail
        with pytest.raises(InvalidRefreshTokenError):
            await auth_service.refresh_tokens(db_session, refresh_token=tokens["refresh_token"])

    @pytest.mark.asyncio
    async def test_logout_unknown_token_is_silent(self, db_session):
        """Logging out with an unknown token must not raise."""
        await auth_service.logout(db_session, refresh_token="unknowntoken")


class TestLogoutAll:
    @pytest.mark.asyncio
    async def test_logout_all_revokes_all_tokens(self, db_session, seed_user):
        for _ in range(3):
            await auth_service.login(db_session, email=seed_user.email, password="Test@1234")
        revoked = await auth_service.logout_all(db_session, user_id=seed_user.id)
        assert revoked == 3
