"""Shared request dependencies: database session, the signed-in user and rate limits."""

import math
import secrets
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import APIKeyCookie, OAuth2PasswordBearer
from sqlalchemy.orm import Session

from due_soon.api.errors import AppError
from due_soon.core.config import get_settings
from due_soon.core.rate_limit import RateLimiter
from due_soon.core.security import read_access_token
from due_soon.db.models import User
from due_soon.db.session import get_db

SESSION_COOKIE = "due_soon_session"
CSRF_COOKIE = "due_soon_csrf"
CSRF_HEADER = "X-CSRF-Token"
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})

DbSession = Annotated[Session, Depends(get_db)]

bearer_token = OAuth2PasswordBearer(
    tokenUrl="/v1/auth/token",
    auto_error=False,
    description="Token from POST /v1/auth/token, sent as `Authorization: Bearer <token>`.",
)
session_cookie = APIKeyCookie(
    name=SESSION_COOKIE,
    auto_error=False,
    description=(
        "Session cookie set by POST /v1/auth/token for the web app. Requests that change data "
        f"also need the `{CSRF_HEADER}` header with the value of the `{CSRF_COOKIE}` cookie."
    ),
)


def _unauthorized(code: str, message: str) -> AppError:
    return AppError(401, code, message, headers={"WWW-Authenticate": "Bearer"})


def _check_csrf(request: Request) -> None:
    header = request.headers.get(CSRF_HEADER, "")
    cookie = request.cookies.get(CSRF_COOKIE, "")
    if not header or not cookie or not secrets.compare_digest(header, cookie):
        raise AppError(
            403, "csrf_failed", f"Send the {CSRF_HEADER} header with the {CSRF_COOKIE} cookie value"
        )


def get_current_user(
    request: Request,
    db: DbSession,
    bearer: Annotated[str | None, Depends(bearer_token)],
    cookie: Annotated[str | None, Depends(session_cookie)],
) -> User:
    if bearer:
        token = bearer
    elif cookie:
        # Browsers attach cookies on their own, so changes must also prove they come from our page
        if request.method not in SAFE_METHODS:
            _check_csrf(request)
        token = cookie
    else:
        raise _unauthorized("not_authenticated", "Sign in first: POST /v1/auth/token")

    claims = read_access_token(token, get_settings().secret_key.get_secret_value())
    user = db.get(User, claims.user_id) if claims is not None else None
    if claims is None or user is None or user.session_version != claims.session_version:
        raise _unauthorized("invalid_token", "The token is invalid or has expired, sign in again")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_now() -> datetime:
    """The current moment; tests replace it to check time-based rules."""
    return datetime.now(UTC)


Now = Annotated[datetime, Depends(get_now)]


def client_address(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def enforce_rate_limit(limiter: RateLimiter, key: str) -> None:
    wait_seconds = limiter.hit(key)
    if wait_seconds is not None:
        raise AppError(
            429,
            "too_many_requests",
            "Too many attempts, try again later",
            headers={"Retry-After": str(max(1, math.ceil(wait_seconds)))},
        )
