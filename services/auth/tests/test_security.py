"""
Tests for Step 3 — security utilities (security.py).

Covers:
- Argon2 password hashing round-trip and mismatch.
- JWT access token creation, decoding, and expiry.
- Refresh token generation uniqueness and SHA-256 hashing determinism.
"""

import pytest
from jose import JWTError

from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)

# ── Password hashing ──────────────────────────────────────────────────────────


class TestPasswordHashing:
    def test_hash_is_not_plaintext(self):
        """The hash must not equal the original password."""
        assert hash_password("Secret@1") != "Secret@1"

    def test_verify_correct_password(self):
        """verify_password must return True for the original plain password."""
        hashed = hash_password("Correct@99")
        assert verify_password("Correct@99", hashed) is True

    def test_verify_wrong_password(self):
        """verify_password must return False for a different password."""
        hashed = hash_password("Correct@99")
        assert verify_password("Wrong@00", hashed) is False

    def test_verify_invalid_hash(self):
        """verify_password must return False (not raise) for a garbage hash."""
        assert verify_password("anything", "not-a-valid-argon2-hash") is False

    def test_two_hashes_of_same_password_differ(self):
        """Each call to hash_password must produce a unique salt."""
        h1 = hash_password("Same@Pass1")
        h2 = hash_password("Same@Pass1")
        assert h1 != h2


# ── JWT access tokens ─────────────────────────────────────────────────────────


class TestJWT:
    def test_create_and_decode_token(self):
        """A token created for subject '42' must decode back to sub='42'."""
        token = create_access_token(subject="42")
        payload = decode_access_token(token)
        assert payload["sub"] == "42"

    def test_extra_claims_present_in_payload(self):
        """Extra claims must appear in the decoded payload."""
        token = create_access_token(subject="7", extra_claims={"role": "admin"})
        payload = decode_access_token(token)
        assert payload["role"] == "admin"

    def test_token_type_claim(self):
        """Payload must carry type='access'."""
        token = create_access_token(subject="1")
        payload = decode_access_token(token)
        assert payload["type"] == "access"

    def test_iat_claim_present(self):
        """Payload must include an issued-at (iat) timestamp."""
        token = create_access_token(subject="1")
        payload = decode_access_token(token)
        assert "iat" in payload

    def test_expired_token_raises(self):
        """Decoding a token whose exp is in the past must raise JWTError."""
        from datetime import UTC, datetime, timedelta

        from jose import jwt

        from app.core.config import settings

        expired_payload = {
            "sub": "99",
            "exp": datetime.now(UTC) - timedelta(seconds=1),
            "iat": datetime.now(UTC) - timedelta(seconds=10),
            "type": "access",
        }
        token = jwt.encode(
            expired_payload,
            settings.RSA_PRIVATE_KEY,
            algorithm=settings.JWT_ALGORITHM,
        )
        with pytest.raises(JWTError):
            decode_access_token(token)

    def test_tampered_token_raises(self):
        """Altering the token payload must cause signature verification to fail."""
        token = create_access_token(subject="1")
        # Flip a character in the payload section
        parts = token.split(".")
        parts[1] = parts[1][:-1] + ("A" if parts[1][-1] != "A" else "B")
        tampered = ".".join(parts)
        with pytest.raises(JWTError):
            decode_access_token(tampered)


# ── Refresh token utilities ───────────────────────────────────────────────────


class TestRefreshToken:
    def test_generated_token_is_64_chars(self):
        """generate_refresh_token must return a 64-character hex string."""
        token = generate_refresh_token()
        assert len(token) == 64
        assert all(c in "0123456789abcdef" for c in token)

    def test_two_tokens_are_unique(self):
        """Each generated token must be unique (no collisions)."""
        tokens = {generate_refresh_token() for _ in range(100)}
        assert len(tokens) == 100

    def test_hash_is_deterministic(self):
        """The same raw token must always produce the same hash."""
        raw = generate_refresh_token()
        assert hash_refresh_token(raw) == hash_refresh_token(raw)

    def test_hash_length_is_64(self):
        """SHA-256 hex digest must be exactly 64 characters."""
        assert len(hash_refresh_token(generate_refresh_token())) == 64

    def test_different_tokens_produce_different_hashes(self):
        """Two distinct tokens must not collide."""
        t1, t2 = generate_refresh_token(), generate_refresh_token()
        assert hash_refresh_token(t1) != hash_refresh_token(t2)
