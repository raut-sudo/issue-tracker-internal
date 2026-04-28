# Auth Service — 10-Step Implementation Guide

> A step-by-step plan to build a standalone **Auth Service** modeled after Threadify's User Service, adapted to a simpler schema (no roles, no events/RabbitMQ, no avatar/bio, integer PKs) with enforced username uniqueness.

---

## Target Database Schema

```sql
-- auth_db
Table users {
  id            int         [pk, increment]
  username      varchar     [unique, not null]
  name          varchar     [not null]
  email         varchar     [unique, not null]
  password_hash varchar     [not null]
  created_at    timestamp   [default: `now()`]
  updated_at    timestamp   [default: `now()`]
}

Table refresh_tokens {
  id            int         [pk, increment]      -- changed from UUID
  token         varchar(64) [unique, not null]    -- SHA-256 of opaque token
  user_id       int         [not null, ref: > users.id, ondelete: CASCADE]
  expires_at    timestamp   [not null]
  revoked       boolean     [not null, default: false]
  created_at    timestamp   [default: `now()`]
}
```

---

## Step 1 — Project Scaffolding & Configuration

**Goal:** Bootstrap the FastAPI project, settings, and database engine.

### Directory structure

```
auth-service/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py          # Pydantic Settings (DATABASE_URL, RSA keys, JWT config)
│   │   ├── database.py        # SQLAlchemy async engine, session, Base, get_db dependency
│   │   ├── logging.py         # configure_logging()
│   │   ├── security.py        # hash_password, verify_password, JWT helpers
│   │   └── exceptions.py      # AppException hierarchy
│   ├── models/
│   ├── schemas/
│   ├── repositories/
│   ├── services/
│   ├── api/
│   └── utils/
│       ├── __init__.py
│       ├── constants.py
│       └── token.py
├── pyproject.toml
├── .env
└── README.md
```

### Key files to create

**`core/config.py`** — Reuse Threadify's pattern with `pydantic-settings`:

```python
class Settings(BaseSettings):
    DATABASE_URL: str                          # e.g. postgresql+asyncpg://...
    RSA_PRIVATE_KEY: str
    RSA_PUBLIC_KEY: str
    JWT_ALGORITHM: str = "RS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    APP_NAME: str = "auth-service"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    ADMIN_USERNAME: str = "admin"
    ADMIN_EMAIL: str = "admin@myapp.com"
    ADMIN_PASSWORD: str = "Admin@123!"
```

> **Difference from Threadify:** No `RABBITMQ_URL`. No role-specific env vars.

**`core/database.py`** — Same as Threadify: `create_async_engine`, `async_sessionmaker`, `get_db` generator with auto-commit / rollback.

**`core/logging.py`** — Copy as-is.

### Dependencies (`pyproject.toml`)

```toml
dependencies = [
    "argon2-cffi>=23.1.0",
    "asyncpg>=0.31.0",
    "cryptography>=46.0.6",
    "fastapi[standard]>=0.135.3",
    "pydantic[email]>=2.12.5",
    "pydantic-settings>=2.13.1",
    "python-jose[cryptography]>=3.5.0",
    "sqlalchemy>=2.0.48",
]
```

> **Removed:** `aio-pika` (no RabbitMQ).

---

## Step 2 — ORM Models (`app/models/`)

**Goal:** Define `User` and `RefreshToken` models matching the target schema.

### `models/user.py`

```python
from datetime import UTC, datetime
from sqlalchemy import DateTime, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("username", name="uq_users_username"),
        UniqueConstraint("email", name="uq_users_email"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(512), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC),
    )

    # Relationships
    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", lazy="noload",
    )
```

### Key differences from Threadify

| Threadify `User` | Auth Service `User` |
|---|---|
| `id` is `UUID` | `id` is `int` (autoincrement) |
| Has `role_id` FK, `role` relationship | **No roles table** — remove entirely |
| Has `avatar_url`, `bio`, `deleted` | **Removed** — add `name` column instead |
| Column-level `unique=True` on username | Explicit `UniqueConstraint` + column index for enforcement |
| `hashed_password` column name | `password_hash` column name (matches target schema) |

### `models/refresh_token.py`

```python
from datetime import UTC, datetime
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    __table_args__ = (UniqueConstraint("token", name="uq_refresh_token"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    token: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False,
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC),
    )

    user: Mapped["User"] = relationship(back_populates="refresh_tokens")

    @property
    def is_expired(self) -> bool:
        return datetime.now(UTC) >= self.expires_at
```

> Same logic as Threadify, only PK/FK types changed from UUID → int.

### `models/__init__.py`

```python
from app.models.user import User
from app.models.refresh_token import RefreshToken

__all__ = ["User", "RefreshToken"]
```

> **No Role model.**

---

## Step 3 — Security Utilities (`app/core/security.py`)

**Goal:** Password hashing (Argon2), JWT access tokens (RS256), refresh token generation.

Copy Threadify's `core/security.py` **as-is** — the entire file is schema-agnostic:

- `hash_password(plain) → str` (Argon2)
- `verify_password(plain, hashed) → bool`
- `create_access_token(subject, extra_claims) → str` (RS256 JWT)
- `generate_refresh_token() → str` (UUID hex)
- `hash_refresh_token(token) → str` (SHA-256)
- `decode_token(token) → dict`

### One change in `create_access_token` claims

Threadify puts `username` and `role` in extra claims. Since we have no roles:

```python
# When calling create_access_token in the service layer:
extra_claims={"username": user.username}   # no "role" claim
```

---

## Step 4 — Constants & Error Messages (`app/utils/constants.py`)

**Goal:** Centralize validation rules, error strings, and config constants.

> **`constants.py` is the Single Source of Truth** for all magic numbers, validation rules, cookie names, and user-facing error messages across the entire auth service. Every schema constraint, exception detail, and cookie config **must** import from here — never hard-code these values inline. This keeps changes atomic (update one place) and makes the codebase grep-friendly.

```python
# ── Token Types ─────────────────────────────────────
TOKEN_TYPE_BEARER = "bearer"
TOKEN_TYPE_ACCESS = "access"

# ── Pagination ──────────────────────────────────────
DEFAULT_PAGE_SKIP = 0
DEFAULT_PAGE_LIMIT = 50

# ── Validation Constraints ──────────────────────────
USERNAME_MIN_LENGTH = 3
USERNAME_MAX_LENGTH = 50
USERNAME_PATTERN = r"^[a-zA-Z0-9_]+$"
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128
NAME_MAX_LENGTH = 100

# ── Cookie Configuration ────────────────────────────
REFRESH_TOKEN_COOKIE = "refresh_token"
AUTH_COOKIE_PATH = "/api/v1/auth"

# ── Error Messages ──────────────────────────────────
ERR_INVALID_ACCESS_TOKEN = "Invalid or expired access token"
ERR_REFRESH_TOKEN_REQUIRED = "Refresh token required"
ERR_USERNAME_TAKEN = "Username already taken"
ERR_EMAIL_REGISTERED = "Email already registered"
ERR_INVALID_CREDENTIALS = "Invalid username or password"
ERR_USER_NOT_FOUND = "User not found"
ERR_USER_UNAVAILABLE = "User account unavailable"
ERR_INVALID_REFRESH_TOKEN = "Invalid or expired refresh token"
ERR_WRONG_PASSWORD = "Current password is incorrect"
```

> **Removed:** All role-related constants (`ROLE_ADMIN`, `ROLE_MOD`, `ROLE_MEMBER`, `DEFAULT_ROLES`), soft-delete messages, admin/permission errors.

---

## Step 5 — Exception Classes (`app/core/exceptions.py`)

**Goal:** Typed domain exceptions for clean error handling.

```python
class AppException(Exception):
    status_code: int = 500
    detail: str = "An unexpected error occurred"
    headers: dict | None = None
    def __init__(self, detail: str | None = None) -> None:
        if detail is not None:
            self.detail = detail
        super().__init__(self.detail)

class UsernameTakenError(AppException):
    status_code = 409; detail = ERR_USERNAME_TAKEN

class EmailAlreadyRegisteredError(AppException):
    status_code = 409; detail = ERR_EMAIL_REGISTERED

class InvalidCredentialsError(AppException):
    status_code = 401; detail = ERR_INVALID_CREDENTIALS

class InvalidRefreshTokenError(AppException):
    status_code = 401; detail = ERR_INVALID_REFRESH_TOKEN

class UserUnavailableError(AppException):
    status_code = 401; detail = ERR_USER_UNAVAILABLE

class InvalidAccessTokenError(AppException):
    status_code = 401; detail = ERR_INVALID_ACCESS_TOKEN
    headers = {"WWW-Authenticate": "Bearer"}

class UserNotFoundError(AppException):
    status_code = 404; detail = ERR_USER_NOT_FOUND

class WrongPasswordError(AppException):
    status_code = 400; detail = ERR_WRONG_PASSWORD
```

> **Removed:** `AccountDeletedError`, `AccountAlreadyDeletedError`, `DefaultRoleMissingError`, `InsufficientPermissionsError`, `CannotModifyAdminError`, `CannotModifySelfError`, `InvalidRoleError`.

---

## Step 6 — Pydantic Schemas (`app/schemas/`)

**Goal:** Request/response models for the API layer.

### `schemas/auth.py`

```python
from pydantic import BaseModel, EmailStr, Field
from app.schemas.user import UserResponse
from app.utils.constants import *

class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=USERNAME_MIN_LENGTH,
                          max_length=USERNAME_MAX_LENGTH,
                          pattern=USERNAME_PATTERN)
    name: str = Field(..., min_length=1, max_length=NAME_MAX_LENGTH)
    email: EmailStr
    password: str = Field(..., min_length=PASSWORD_MIN_LENGTH,
                          max_length=PASSWORD_MAX_LENGTH)

class LoginRequest(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = TOKEN_TYPE_BEARER

class AccessTokenResponse(BaseModel):
    access_token: str
    token_type: str = TOKEN_TYPE_BEARER

class AuthResponse(BaseModel):
    user: UserResponse
    access_token: str
    token_type: str = TOKEN_TYPE_BEARER

class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=PASSWORD_MIN_LENGTH,
                              max_length=PASSWORD_MAX_LENGTH)
```

### Key difference: `RegisterRequest` has `name` field, no `bio`/`avatar_url`.

### `schemas/user.py`

```python
from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from app.utils.constants import *

class UserResponse(BaseModel):
    id: int
    username: str
    name: str
    email: EmailStr
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

class UserUpdate(BaseModel):
    username: str | None = Field(default=None, min_length=USERNAME_MIN_LENGTH,
                                 max_length=USERNAME_MAX_LENGTH,
                                 pattern=USERNAME_PATTERN)
    name: str | None = Field(default=None, min_length=1, max_length=NAME_MAX_LENGTH)
    email: EmailStr | None = None
```

> **No** `RoleResponse`, `RoleUpdateRequest`, `UserListResponse`, `deleted` field.

---

## Step 7 — Repository Layer (`app/repositories/`)

**Goal:** Thin async DB access functions (no business logic).

### `repositories/user_repo.py`

```python
import logging
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User

logger = logging.getLogger(__name__)


async def create_user(db: AsyncSession, *, username: str, name: str,
                      email: str, password_hash: str) -> User:
    user = User(username=username, name=name, email=email,
                password_hash=password_hash)
    db.add(user)
    await db.flush()
    await db.refresh(user)
    logger.info("User created: %s (id=%s)", username, user.id)
    return user


async def get_user_by_id(db: AsyncSession, user_id: int) -> User | None:
    return await db.get(User, user_id)


async def get_user_by_username(db: AsyncSession, username: str) -> User | None:
    result = await db.execute(select(User).where(User.username == username))
    return result.scalar_one_or_none()


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def update_user(db: AsyncSession, user: User, **fields) -> User:
    for key, value in fields.items():
        setattr(user, key, value)
    await db.flush()
    await db.refresh(user)
    return user
```

> **Removed:** `seed_default_roles`, `seed_admin_user`, `list_users`, `soft_delete_user`, role queries. UUID → int for `user_id`.

### `repositories/token_repo.py`

Same as Threadify but with `int` user_id:

```python
async def create_refresh_token(db, *, user_id: int, token: str,
                               expires_days: int = 7) -> RefreshToken: ...
async def get_refresh_token(db, token: str) -> RefreshToken | None: ...
async def revoke_token(db, refresh_token: RefreshToken) -> None: ...
async def revoke_all_user_tokens(db, user_id: int) -> int: ...
```

Logic is identical — copy from Threadify and change UUID type hints to `int`.

---

## Step 8 — Service Layer (`app/services/`)

**Goal:** Business logic for registration, login, token refresh, logout, and profile management.

### `services/auth_service.py`

```python
async def register(db, *, username, name, email, password) -> tuple[User, dict]:
    # 1. Check username uniqueness  → raise UsernameTakenError
    # 2. Check email uniqueness     → raise EmailAlreadyRegisteredError
    # 3. Hash password (Argon2)
    # 4. Create user via user_repo.create_user(...)
    # 5. Issue token pair via _issue_tokens()
    # 6. Return (user, tokens)
    # *** NO role lookup, NO event publishing ***

async def login(db, *, username, password) -> tuple[User, dict]:
    # 1. Look up user by username
    # 2. Verify password              → raise InvalidCredentialsError
    # 3. Issue token pair
    # *** NO deleted-account check (no soft-delete) ***

async def refresh_tokens(db, *, refresh_token: str) -> dict:
    # 1. Hash the raw token, look up in DB
    # 2. Validate: not revoked, not expired → raise InvalidRefreshTokenError
    # 3. Verify user still exists           → raise UserUnavailableError
    # 4. Revoke old token (rotation)
    # 5. Issue new token pair
    # Same flow as Threadify

async def logout(db, *, refresh_token: str) -> None:
    # Revoke single token (same as Threadify)

async def logout_all(db, *, user_id: int) -> int:
    # Revoke all user tokens (same as Threadify)

async def _issue_tokens(db, user) -> dict:
    access = create_access_token(
        subject=str(user.id),
        extra_claims={"username": user.username},  # no "role"
    )
    raw_refresh = generate_refresh_token()
    await token_repo.create_refresh_token(
        db, user_id=user.id,
        token=hash_refresh_token(raw_refresh),
        expires_days=settings.REFRESH_TOKEN_EXPIRE_DAYS,
    )
    return {"access_token": access, "refresh_token": raw_refresh,
            "token_type": TOKEN_TYPE_BEARER}
```

### `services/user_service.py`

```python
async def get_profile(db, *, user_id: int) -> User:
    # Fetch user, raise UserNotFoundError if missing

async def update_profile(db, *, user: User, username=None, name=None, email=None) -> User:
    # Check username uniqueness if changed → UsernameTakenError
    # Check email uniqueness if changed    → EmailAlreadyRegisteredError
    # Apply fields via user_repo.update_user()
    # *** NO event publishing ***

async def change_password(db, *, user: User, current_password, new_password) -> None:
    # Verify current password → WrongPasswordError
    # Hash new password, update, revoke all tokens
```

> **Removed:** `list_users`, `change_user_role`, `ban_user`, `delete_account` — no admin/role/soft-delete features.

---

## Step 9 — API Routes & Auth Dependencies (`app/api/`)

**Goal:** HTTP endpoints and JWT-based authentication dependency.

### `api/deps.py`

```python
async def get_current_user(credentials, db) -> User:
    # 1. Decode JWT from Authorization header
    # 2. Extract user_id from "sub" claim
    # 3. Fetch user from DB
    # 4. Return user or raise InvalidAccessTokenError
    # *** No deleted check, no admin dependency ***
```

> **Removed:** `require_admin` dependency (no roles).

### `api/v1/auth.py` — Auth routes

| Method | Path | Description | Threadify equivalent |
|--------|------|-------------|---------------------|
| `POST` | `/api/v1/auth/signup` | Register → returns user + access token + sets refresh cookie | Same |
| `POST` | `/api/v1/auth/login` | Login → same flow | Same |
| `POST` | `/api/v1/auth/refresh` | Rotate refresh token (cookie or body) → new access token | Same |
| `POST` | `/api/v1/auth/logout` | Revoke refresh token, clear cookie | Same |

Cookie handling (`_set_refresh_cookie`, `_clear_refresh_cookie`) — copy as-is from Threadify.

### `api/v1/users.py` — User profile routes

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/users/me` | Get current user's profile |
| `PATCH` | `/api/v1/users/me` | Update username / name / email |
| `PUT` | `/api/v1/users/me/password` | Change password |

> **Removed:** `DELETE /users/me`, `GET /users/` (admin list), entire `/admin/users` router.

### `api/v1/__init__.py`

```python
router = APIRouter()
router.include_router(auth_router)
router.include_router(users_router)
# No admin_router
```

---

## Step 10 — Application Entrypoint & Username Uniqueness Enforcement (`app/main.py`)

**Goal:** Wire everything together, create tables, seed admin, enforce constraints.

### `main.py`

```python
@asynccontextmanager
async def lifespan(_app: FastAPI):
    # 1. Create all tables (Base.metadata.create_all)
    # 2. Seed admin user if not exists
    # 3. Yield
    # 4. Dispose engine on shutdown
    # *** NO RabbitMQ connect/close ***
    # *** NO role seeding (no roles table) ***
```

### Admin seeding (simplified)

```python
async def seed_admin_user(db, *, username, name, email, password):
    existing = await user_repo.get_user_by_username(db, username)
    if existing:
        return None
    user = User(
        username=username, name=name, email=email,
        password_hash=hash_password(password),
    )
    db.add(user)
    await db.flush()
    return user
```

### Username uniqueness — enforced at **3 layers**

1. **Database layer** — `UniqueConstraint("username", name="uq_users_username")` on the model (Step 2). This is the ultimate guard.

2. **Service layer** — Pre-check before INSERT/UPDATE:
   ```python
   existing = await user_repo.get_user_by_username(db, username)
   if existing and existing.id != current_user.id:
       raise UsernameTakenError()
   ```

3. **API layer** — Pydantic schema enforces format (`^[a-zA-Z0-9_]+$`), and a global exception handler catches `IntegrityError` from asyncpg as a safety net:

   ```python
   from sqlalchemy.exc import IntegrityError

   @app.exception_handler(IntegrityError)
   async def integrity_error_handler(request, exc):
       detail = str(exc.orig)
       if "uq_users_username" in detail:
           return JSONResponse(status_code=409,
                               content={"detail": ERR_USERNAME_TAKEN})
       if "uq_users_email" in detail:
           return JSONResponse(status_code=409,
                               content={"detail": ERR_EMAIL_REGISTERED})
       return JSONResponse(status_code=409,
                           content={"detail": "Duplicate value conflict"})
   ```

   This handles race conditions where two concurrent requests pass the service-layer check.

---

## Summary — What Changed from Threadify

| Aspect | Threadify User Service | New Auth Service |
|--------|----------------------|------------------|
| **Primary keys** | UUID | Integer (autoincrement) |
| **User fields** | username, email, hashed_password, avatar_url, bio, deleted, role_id | username, name, email, password_hash |
| **Roles** | Separate `roles` table + FK | None |
| **Soft delete** | `deleted` boolean flag | Not supported |
| **Events** | RabbitMQ publisher (`aio-pika`) | None — no event bus |
| **Admin endpoints** | Role change, ban user | None |
| **Username uniqueness** | Column `unique=True` only | 3-layer enforcement (DB constraint + service check + IntegrityError handler) |
| **Dependencies** | 10 packages incl. `aio-pika` | 8 packages (no `aio-pika`) |
| **Token flow** | Identical | Identical (Argon2 + RS256 JWT + SHA-256 hashed opaque refresh + rotation) |
| **Auth flow** | Identical (signup/login/refresh/logout) | Identical |

---

## Step 11 — Unit Tests (`tests/`)

**Goal:** Validate every layer in isolation using `pytest` + `pytest-asyncio` with an async SQLite or mocked DB.

### Test structure

```
tests/
├── __init__.py
├── conftest.py                      # Shared fixtures: async engine, session, test client, fake user
├── test_security.py                 # hash_password, verify_password, JWT encode/decode
├── test_repositories/
│   ├── __init__.py
│   ├── test_user_repo.py            # create, get_by_id/username/email, update
│   └── test_token_repo.py           # create, get, revoke, revoke_all
├── test_services/
│   ├── __init__.py
│   ├── test_auth_service.py         # register, login, refresh, logout, logout_all
│   └── test_user_service.py         # get_profile, update_profile, change_password
└── test_api/
    ├── __init__.py
    ├── test_auth_routes.py          # POST signup/login/refresh/logout
    └── test_user_routes.py          # GET/PATCH /me, PUT /me/password
```

### `tests/conftest.py` — shared fixtures

```python
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import app
from app.models.user import User

TEST_DATABASE_URL = "sqlite+aiosqlite:///"


@pytest_asyncio.fixture()
async def async_engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture()
async def db_session(async_engine):
    session_factory = async_sessionmaker(async_engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture()
async def client(db_session):
    """HTTPX async test client with DB session override."""
    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture()
async def seed_user(db_session: AsyncSession):
    """Insert a test user and return the ORM instance."""
    user = User(
        username="testuser",
        name="Test User",
        email="test@example.com",
        password_hash=hash_password("Test@1234"),
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    return user
```

### What to test per layer

| Layer | What to assert | Isolation strategy |
|-------|---------------|--------------------|
| **`core/security.py`** | Argon2 round-trip, JWT encode→decode, refresh token hash determinism | Pure functions — no mocking needed |
| **Repositories** | CRUD correctness, uniqueness constraint raises `IntegrityError` | Real async SQLite session from `db_session` fixture |
| **Services** | Business rules: duplicate username → `UsernameTakenError`, bad password → `InvalidCredentialsError`, token rotation revokes old token | Real DB session; test expected exceptions with `pytest.raises` |
| **API routes** | HTTP status codes, response shapes, cookie set/clear, auth header required | `client` fixture hitting the real FastAPI app with overridden DB |

### Example: `tests/test_services/test_auth_service.py`

```python
import pytest
from app.services import auth_service
from app.core.exceptions import UsernameTakenError, InvalidCredentialsError


@pytest.mark.asyncio
async def test_register_success(db_session):
    user, tokens = await auth_service.register(
        db_session, username="newuser", name="New",
        email="new@example.com", password="Strong@123",
    )
    assert user.id is not None
    assert tokens["access_token"]
    assert tokens["refresh_token"]


@pytest.mark.asyncio
async def test_register_duplicate_username(db_session, seed_user):
    with pytest.raises(UsernameTakenError):
        await auth_service.register(
            db_session, username=seed_user.username, name="Dup",
            email="other@example.com", password="Strong@123",
        )


@pytest.mark.asyncio
async def test_login_wrong_password(db_session, seed_user):
    with pytest.raises(InvalidCredentialsError):
        await auth_service.login(
            db_session, username=seed_user.username, password="wrong",
        )
```

### Test dependencies (`pyproject.toml` — dev group)

```toml
[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.23",
    "httpx>=0.27",
    "aiosqlite>=0.20",
]
```

### Running tests

```bash
pytest tests/ -v --asyncio-mode=auto
```

---

## File Checklist

```
app/
├── __init__.py
├── main.py                          # Lifespan, exception handlers, router mount
├── core/
│   ├── __init__.py
│   ├── config.py                    # Settings (no RABBITMQ_URL)
│   ├── database.py                  # Engine, session, get_db
│   ├── logging.py                   # configure_logging
│   ├── security.py                  # Argon2, JWT, refresh token utils
│   └── exceptions.py               # Domain exceptions (reduced set)
├── models/
│   ├── __init__.py
│   ├── user.py                      # int PK, username/name/email/password_hash
│   └── refresh_token.py             # int PK, int FK to users
├── schemas/
│   ├── __init__.py
│   ├── auth.py                      # Register/Login/Token schemas
│   ├── common.py                    # MessageResponse
│   └── user.py                      # UserResponse, UserUpdate
├── repositories/
│   ├── __init__.py
│   ├── user_repo.py                 # CRUD (no roles, no list, no soft-delete)
│   └── token_repo.py                # Token CRUD (int user_id)
├── services/
│   ├── __init__.py
│   ├── auth_service.py              # register, login, refresh, logout (no events)
│   └── user_service.py              # get_profile, update_profile, change_password
├── api/
│   ├── __init__.py
│   ├── deps.py                      # get_current_user (no require_admin)
│   └── v1/
│       ├── __init__.py              # Mounts auth + users routers
│       ├── auth.py                  # signup, login, refresh, logout
│       └── users.py                 # /me endpoints only
└── utils/
    ├── __init__.py
    ├── constants.py                 # No role constants
    └── token.py                     # generate_tokens, verify_access_token
```
