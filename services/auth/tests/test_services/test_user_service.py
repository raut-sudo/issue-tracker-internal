"""
Tests for user service (get_profile, update_profile, change_password).
"""

import pytest

from app.core.exceptions import (
    EmailAlreadyRegisteredError,
    UserNotFoundError,
    WrongPasswordError,
)
from app.services import auth as auth_service
from app.services import user as user_service


class TestGetProfile:
    @pytest.mark.asyncio
    async def test_get_profile_success(self, db_session, seed_user):
        user = await user_service.get_profile(db_session, user_id=seed_user.id)
        assert user.id == seed_user.id

    @pytest.mark.asyncio
    async def test_get_profile_missing(self, db_session):
        with pytest.raises(UserNotFoundError):
            await user_service.get_profile(db_session, user_id=99999)


class TestUpdateProfile:
    @pytest.mark.asyncio
    async def test_update_email(self, db_session, seed_user):
        updated = await user_service.update_profile(
            db_session, user=seed_user, email="newemail@test.com"
        )
        assert updated.email == "newemail@test.com"

    @pytest.mark.asyncio
    async def test_update_same_email_is_noop(self, db_session, seed_user):
        updated = await user_service.update_profile(
            db_session, user=seed_user, email=seed_user.email
        )
        assert updated.email == seed_user.email

    @pytest.mark.asyncio
    async def test_update_duplicate_email_raises(self, db_session, seed_user):
        other, _ = await auth_service.register(
            db_session,
            name="Other",
            email="other@test.com",
            password="Strong@123",
        )
        with pytest.raises(EmailAlreadyRegisteredError):
            await user_service.update_profile(db_session, user=other, email=seed_user.email)

    @pytest.mark.asyncio
    async def test_update_no_fields_is_noop(self, db_session, seed_user):
        updated = await user_service.update_profile(db_session, user=seed_user)
        assert updated.id == seed_user.id


class TestChangePassword:
    @pytest.mark.asyncio
    async def test_change_password_success(self, db_session, seed_user):
        _, tokens = await auth_service.login(
            db_session, email=seed_user.email, password="Test@1234"
        )
        await user_service.change_password(
            db_session,
            user=seed_user,
            current_password="Test@1234",
            new_password="NewPass@99",
        )
        from app.core.exceptions import InvalidRefreshTokenError

        with pytest.raises(InvalidRefreshTokenError):
            await auth_service.refresh_tokens(db_session, refresh_token=tokens["refresh_token"])

    @pytest.mark.asyncio
    async def test_change_password_wrong_current(self, db_session, seed_user):
        with pytest.raises(WrongPasswordError):
            await user_service.change_password(
                db_session,
                user=seed_user,
                current_password="WrongPass",
                new_password="NewPass@99",
            )
