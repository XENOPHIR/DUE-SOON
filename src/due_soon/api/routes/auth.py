"""Registration, sign-in and sign-out."""

from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from due_soon.api.deps import (
    CSRF_COOKIE,
    SESSION_COOKIE,
    CurrentUser,
    DbSession,
    client_address,
    enforce_rate_limit,
)
from due_soon.api.errors import AppError, error_doc
from due_soon.api.schemas import RegisterRequest, TokenResponse, UserOut
from due_soon.core.config import get_settings
from due_soon.core.security import (
    create_access_token,
    hash_invite_code,
    hash_password,
    new_csrf_token,
    verify_password,
)
from due_soon.db.models import InviteCode, User

router = APIRouter(prefix="/auth", tags=["auth"])


def _usable_invite(db: Session, code: str | None) -> InviteCode | None:
    if not code:
        return None
    return db.scalar(
        select(InviteCode)
        .where(
            InviteCode.code_hash == hash_invite_code(code),
            InviteCode.used_at.is_(None),
            InviteCode.expires_at > func.now(),
        )
        .with_for_update()  # two registrations cannot use the same code at once
    )


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    summary="Create an account",
    responses={
        **error_doc(403, "Registration is closed, or the invite code is not valid"),
        **error_doc(409, "An account with this email already exists"),
        **error_doc(422, "Validation error"),
        **error_doc(429, "Too many attempts from this address"),
    },
)
def register(payload: RegisterRequest, request: Request, db: DbSession) -> UserOut:
    enforce_rate_limit(request.app.state.register_limiter, client_address(request))
    mode = get_settings().registration_mode
    if mode == "closed":
        raise AppError(403, "registration_closed", "Registration is closed")

    invite = None
    if mode == "invite":
        invite = _usable_invite(db, payload.invite_code)
        if invite is None:
            raise AppError(403, "invalid_invite", "The invite code is missing, used or expired")

    user = User(email=payload.email, password_hash=hash_password(payload.password))
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise AppError(409, "email_taken", "An account with this email already exists") from None
    if invite is not None:
        invite.used_at = datetime.now(UTC)
        invite.used_by_id = user.id
    db.commit()
    return UserOut.model_validate(user)


@router.post(
    "/token",
    summary="Sign in: get a token and a session cookie",
    description=(
        "Send the email as `username` in the OAuth2 password form. The response has a Bearer "
        "token for scripts and sets an HttpOnly session cookie plus a CSRF cookie for the web app."
    ),
    responses={
        **error_doc(401, "Wrong email or password"),
        **error_doc(422, "Validation error"),
        **error_doc(429, "Too many attempts from this address"),
    },
)
def sign_in(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    request: Request,
    response: Response,
    db: DbSession,
) -> TokenResponse:
    enforce_rate_limit(request.app.state.login_limiter, client_address(request))
    user = db.scalar(select(User).where(User.email == form.username.strip().lower()))
    if user is None or not verify_password(user.password_hash, form.password):
        if user is None:
            verify_password(None, form.password)  # same work as a wrong password
        raise AppError(
            401,
            "invalid_credentials",
            "Wrong email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    settings = get_settings()
    lifetime = timedelta(days=settings.token_lifetime_days)
    token = create_access_token(
        user.id, user.session_version, settings.secret_key.get_secret_value(), lifetime
    )
    max_age = int(lifetime.total_seconds())
    cookie_options = {"max_age": max_age, "secure": settings.cookie_secure, "samesite": "lax"}
    response.set_cookie(SESSION_COOKIE, token, httponly=True, **cookie_options)
    response.set_cookie(CSRF_COOKIE, new_csrf_token(), httponly=False, **cookie_options)
    return TokenResponse(access_token=token, expires_in=max_age)


@router.delete(
    "/token",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Sign out on every device",
    description=(
        "Every token issued so far stops working and the session cookies are removed. "
        "With the session cookie, send the CSRF header as well."
    ),
    responses={
        **error_doc(401, "Not signed in"),
        **error_doc(403, "CSRF check failed (cookie sign-in only)"),
    },
)
def sign_out(user: CurrentUser, response: Response, db: DbSession) -> None:
    user.session_version += 1
    db.commit()
    secure = get_settings().cookie_secure
    response.delete_cookie(SESSION_COOKIE, secure=secure, httponly=True, samesite="lax")
    response.delete_cookie(CSRF_COOKIE, secure=secure, samesite="lax")
