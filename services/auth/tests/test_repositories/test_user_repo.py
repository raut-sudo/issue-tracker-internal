"""
Tests for Steps 1 & 7 — Settings, database wiring, and user repository.
"""

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import settings
from app.core.database import Base, get_db
from app.repositories import user as user_repo

# ── Settings ──────────────────────────────────────────────────────────────────


class TestSettings:
    def test_database_url_loaded(self):
        """DATABASE_URL must be present and start with the asyncpg driver."""
        assert settings.DATABASE_URL
        assert "postgresql+asyncpg" in settings.DATABASE_URL

    def test_rsa_keys_loaded(self):
        """Both RSA keys must be present (loaded from .env PEM strings)."""
        assert settings.RSA_PRIVATE_KEY.startswith("-----BEGIN")
        assert settings.RSA_PUBLIC_KEY.startswith("-----BEGIN")

    def test_jwt_algorithm_default(self):
        assert settings.JWT_ALGORITHM == "RS256"

    def test_access_token_expire_is_positive(self):
        assert settings.ACCESS_TOKEN_EXPIRE_MINUTES > 0

    def test_refresh_token_expire_is_positive(self):
        assert settings.REFRESH_TOKEN_EXPIRE_DAYS > 0

    def test_app_name_default(self):
        assert settings.APP_NAME == "auth-service"

    def test_log_level_is_string(self):
        assert isinstance(settings.LOG_LEVEL, str)
        assert settings.LOG_LEVEL.upper() in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


# ── Database metadata ─────────────────────────────────────────────────────────


class TestDatabaseMetadata:
    def test_users_table_registered(self):
        import app.models  # noqa: F401

        assert "users" in Base.metadata.tables

    def test_refresh_tokens_table_registered(self):
        import app.models  # noqa: F401

        assert "refresh_tokens" in Base.metadata.tables

    def test_users_columns(self):
        import app.models  # noqa: F401

        columns = {c.name for c in Base.metadata.tables["users"].columns}
        assert columns == {
            "id",
            "name",
            "email",
            "password_hash",
            "created_at",
            "updated_at",
        }

    def test_refresh_tokens_columns(self):
        import app.models  # noqa: F401

        columns = {c.name for c in Base.metadata.tables["refresh_tokens"].columns}
        assert columns == {"id", "token", "user_id", "expires_at", "revoked", "created_at"}


# ── get_db dependency ─────────────────────────────────────────────────────────


class TestGetDb:
    @pytest.mark.asyncio
    async def test_get_db_yields_async_session(self, async_engine, monkeypatch):
        factory = async_sessionmaker(async_engine, expire_on_commit=False)
        monkeypatch.setattr("app.core.database.AsyncSessionLocal", factory)

        gen = get_db()
        session = await gen.__anext__()
        assert isinstance(session, AsyncSession)

        try:
            await gen.aclose()
        except StopAsyncIteration:
            pass


# ── User repository ───────────────────────────────────────────────────────────


class TestUserRepository:
    @pytest.mark.asyncio
    async def test_create_user(self, db_session):
        user = await user_repo.create_user(
            db_session,
            name="Alice",
            email="alice@test.com",
            password_hash="hash",
        )
        assert user.id is not None
        assert user.name == "Alice"

    @pytest.mark.asyncio
    async def test_get_user_by_id(self, db_session, seed_user):
        found = await user_repo.get_user_by_id(db_session, seed_user.id)
        assert found is not None and found.id == seed_user.id

    @pytest.mark.asyncio
    async def test_get_user_by_id_missing(self, db_session):
        assert await user_repo.get_user_by_id(db_session, 99999) is None

    @pytest.mark.asyncio
    async def test_get_user_by_email(self, db_session, seed_user):
        found = await user_repo.get_user_by_email(db_session, seed_user.email)
        assert found is not None and found.email == seed_user.email

    @pytest.mark.asyncio
    async def test_get_user_by_email_missing(self, db_session):
        assert await user_repo.get_user_by_email(db_session, "no@body.com") is None

    @pytest.mark.asyncio
    async def test_get_similar_names(self, db_session):
        await user_repo.create_user(
            db_session, name="John Doe", email="jd1@test.com", password_hash="h"
        )
        await user_repo.create_user(
            db_session, name="John Doe 1", email="jd2@test.com", password_hash="h"
        )
        await user_repo.create_user(
            db_session, name="Jane Smith", email="js@test.com", password_hash="h"
        )
        similar = await user_repo.get_similar_names(db_session, "john doe")
        assert len(similar) == 2
        assert "John Doe" in similar
        assert "John Doe 1" in similar

    @pytest.mark.asyncio
    async def test_update_user(self, db_session, seed_user):
        updated = await user_repo.update_user(db_session, seed_user, email="new@test.com")
        assert updated.email == "new@test.com"

    @pytest.mark.asyncio
    async def test_duplicate_name_raises(self, db_session, seed_user):
        with pytest.raises(IntegrityError):
            await user_repo.create_user(
                db_session,
                name=seed_user.name,
                email="other@test.com",
                password_hash="hash",
            )
