"""
Shared pytest fixtures for the auth service test suite.

All fixtures use an in-memory async SQLite database so tests are fast,
isolated, and require no running Postgres instance.  The ``client`` fixture
overrides FastAPI's ``get_db`` dependency so route tests also hit SQLite.
"""

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import app
from app.models.user import User

# In-memory SQLite — a fresh DB for every test session.
TEST_DATABASE_URL = "sqlite+aiosqlite://"


@pytest_asyncio.fixture()
async def async_engine():
    """Create all tables in an in-memory SQLite DB and yield the engine.

    Enables ``PRAGMA foreign_keys = ON`` so that ON DELETE CASCADE constraints
    (defined on the ForeignKey) are enforced in SQLite — matching Postgres behaviour.
    Tables are dropped after the test to guarantee a clean slate.
    """
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)

    @event.listens_for(engine.sync_engine, "connect")
    def _set_sqlite_pragma(dbapi_conn, _connection_record):
        """Enable FK enforcement — required for ON DELETE CASCADE in SQLite."""
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture()
async def db_session(async_engine):
    """Yield an async session bound to the test engine.

    The session is rolled back after every test so no state leaks between tests.
    """
    session_factory = async_sessionmaker(async_engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture()
async def client(db_session: AsyncSession):
    """Return an HTTPX async test client with the DB dependency overridden.

    Route handlers will use the same SQLite session as the test, so assertions
    against the DB are consistent with what the API returns.
    """

    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture()
async def seed_user(db_session: AsyncSession) -> User:
    """Insert a test user and return the flushed ORM instance.

    Password is ``Test@1234`` (plain) hashed with Argon2.
    """
    user = User(
        name="Test User",
        email="test@example.com",
        password_hash=hash_password("Test@1234"),
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    return user
