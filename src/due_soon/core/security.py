"""Passwords, login tokens, CSRF tokens and invite codes."""

import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

# Name of the signing algorithm, not a secret
TOKEN_ALGORITHM = "HS256"  # noqa: S105

password_hasher = PasswordHasher()
# Checked when the email is unknown, so "no such user" takes as long as "wrong password"
_UNKNOWN_USER_HASH = password_hasher.hash(secrets.token_urlsafe(16))


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    """Check a password. Without a hash (unknown user) it does the same work and fails."""
    try:
        password_hasher.verify(password_hash or _UNKNOWN_USER_HASH, password)
    except (VerificationError, InvalidHashError):
        return False
    return password_hash is not None


@dataclass(frozen=True)
class TokenClaims:
    user_id: int
    session_version: int


def create_access_token(
    user_id: int,
    session_version: int,
    secret_key: str,
    lifetime: timedelta,
    now: datetime | None = None,
) -> str:
    issued_at = now or datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "sv": session_version,
        "iat": issued_at,
        "exp": issued_at + lifetime,
    }
    return jwt.encode(payload, secret_key, algorithm=TOKEN_ALGORITHM)


def read_access_token(token: str, secret_key: str) -> TokenClaims | None:
    """Claims of a valid token, or None if it is malformed, tampered with or expired."""
    try:
        payload = jwt.decode(
            token,
            secret_key,
            algorithms=[TOKEN_ALGORITHM],
            options={"require": ["sub", "sv", "iat", "exp"]},
        )
        return TokenClaims(user_id=int(payload["sub"]), session_version=int(payload["sv"]))
    except (jwt.InvalidTokenError, ValueError, TypeError):
        return None


def new_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def new_invite_code() -> str:
    return secrets.token_urlsafe(12)


def hash_invite_code(code: str) -> str:
    return hashlib.sha256(code.strip().encode()).hexdigest()
