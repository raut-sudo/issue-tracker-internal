"""
Tests for Step 2 — ORM models (User and RefreshToken).

Verifies that:
- User and RefreshToken can be persisted and retrieved.
- Unique constraints raise IntegrityError on duplicates.
- RefreshToken.is_expired behaves correctly.
- Cascade delete removes tokens when parent user is deleted.
"""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password
from app.models.refresh_token import RefreshToken
from app.models.user import User

# ── User model ────────────────────────────────────────────────────────────────


class TestUserModel:
    @pytest.mark.asyncio
    async def test_create_and_retrieve_user(self, db_session):
        """A user added to the session should be retrievable by id."""
        user = User(
            name="Alice Smith",
            email="alice@example.com",
            password_hash=hash_password("Secret@1"),
        )
        db_session.add(user)
        await db_session.flush()
        await db_session.refresh(user)

        assert user.id is not None
        assert user.name == "Alice Smith"
        assert user.created_at is not None
        assert user.updated_at is not None

    @pytest.mark.asyncio
    async def test_duplicate_name_raises_integrity_error(self, db_session):
        """Inserting two users with the same name must raise IntegrityError."""
        for email in ("a@x.com", "b@x.com"):
            db_session.add(User(name="Dup Name", email=email, password_hash="hash"))
        with pytest.raises(IntegrityError):
            await db_session.flush()

    @pytest.mark.asyncio
    async def test_duplicate_email_raises_integrity_error(self, db_session):
        """Inserting two users with the same email must raise IntegrityError."""
        for name in ("User One", "User Two"):
            db_session.add(User(name=name, email="dup@example.com", password_hash="hash"))
        with pytest.raises(IntegrityError):
            await db_session.flush()

    @pytest.mark.asyncio
    async def test_repr(self, db_session, seed_user):
        assert "Test User" in repr(seed_user)


# ── RefreshToken model ────────────────────────────────────────────────────────


class TestRefreshTokenModel:
    @pytest.mark.asyncio
    async def test_create_refresh_token(self, db_session, seed_user):
        """A RefreshToken linked to an existing user should persist."""
        token = RefreshToken(
            token="a" * 64,
            user_id=seed_user.id,
            expires_at=datetime.now(UTC) + timedelta(days=7),
        )
        db_session.add(token)
        await db_session.flush()
        await db_session.refresh(token)

        assert token.id is not None
        assert token.revoked is False

    @pytest.mark.asyncio
    async def test_is_expired_false_for_future_token(self, db_session, seed_user):
        """A token with a future expiry should not be considered expired."""
        token = RefreshToken(
            token="b" * 64,
            user_id=seed_user.id,
            expires_at=datetime.now(UTC) + timedelta(days=7),
        )
        db_session.add(token)
        await db_session.flush()

        assert token.is_expired is False

    @pytest.mark.asyncio
    async def test_is_expired_true_for_past_token(self, db_session, seed_user):
        """A token with a past expiry must be considered expired."""
        token = RefreshToken(
            token="c" * 64,
            user_id=seed_user.id,
            expires_at=datetime.now(UTC) - timedelta(seconds=1),
        )
        db_session.add(token)
        await db_session.flush()

        assert token.is_expired is True

    @pytest.mark.asyncio
    async def test_cascade_delete_removes_tokens(self, db_session, seed_user):
        """Deleting a user must cascade-delete all their refresh tokens."""
        token = RefreshToken(
            token="d" * 64,
            user_id=seed_user.id,
            expires_at=datetime.now(UTC) + timedelta(days=7),
        )
        db_session.add(token)
        await db_session.flush()

        await db_session.delete(seed_user)
        await db_session.flush()

        result = await db_session.execute(
            select(RefreshToken).where(RefreshToken.user_id == seed_user.id)
        )
        assert result.scalars().all() == []

    @pytest.mark.asyncio
    async def test_repr(self, db_session, seed_user):
        token = RefreshToken(
            token="e" * 64,
            user_id=seed_user.id,
            expires_at=datetime.now(UTC) + timedelta(days=7),
        )
        db_session.add(token)
        await db_session.flush()

        assert "RefreshToken" in repr(token)


# ── Token repository ──────────────────────────────────────────────────────────


class TestTokenRepository:
    @pytest.mark.asyncio
    async def test_create_refresh_token(self, db_session, seed_user):
        from app.repositories import token as token_repo

        record = await token_repo.create_refresh_token(
            db_session, user_id=seed_user.id, token="a" * 64
        )
        assert record.id is not None
        assert record.revoked is False

    @pytest.mark.asyncio
    async def test_get_refresh_token(self, db_session, seed_user):
        from app.repositories import token as token_repo

        await token_repo.create_refresh_token(db_session, user_id=seed_user.id, token="b" * 64)
        found = await token_repo.get_refresh_token(db_session, "b" * 64)
        assert found is not None

    @pytest.mark.asyncio
    async def test_get_refresh_token_missing(self, db_session):
        from app.repositories import token as token_repo

        assert await token_repo.get_refresh_token(db_session, "z" * 64) is None

    @pytest.mark.asyncio
    async def test_revoke_token(self, db_session, seed_user):
        from app.repositories import token as token_repo

        record = await token_repo.create_refresh_token(
            db_session, user_id=seed_user.id, token="c" * 64
        )
        await token_repo.revoke_token(db_session, record)
        assert record.revoked is True

    @pytest.mark.asyncio
    async def test_revoke_all_user_tokens(self, db_session, seed_user):
        from app.repositories import token as token_repo

        for suffix in ("d", "e", "f"):
            await token_repo.create_refresh_token(
                db_session, user_id=seed_user.id, token=suffix * 64
            )
        revoked_count = await token_repo.revoke_all_user_tokens(db_session, seed_user.id)
        assert revoked_count == 3

    @pytest.mark.asyncio
    async def test_revoke_all_skips_already_revoked(self, db_session, seed_user):
        from app.repositories import token as token_repo

        record = await token_repo.create_refresh_token(
            db_session, user_id=seed_user.id, token="g" * 64
        )
        await token_repo.revoke_token(db_session, record)
        # Only 0 active tokens remain — revoke_all should return 0
        revoked_count = await token_repo.revoke_all_user_tokens(db_session, seed_user.id)
        assert revoked_count == 0
