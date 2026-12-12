from datetime import UTC, datetime, timedelta

from sqlalchemy import delete

from due_soon.core.config import get_settings
from due_soon.core.rate_limit import RateLimiter
from due_soon.core.security import create_access_token, hash_invite_code
from due_soon.db.models import InviteCode, User

EMAIL = "student@example.com"
PASSWORD = "correct-horse-battery"


def register(client, email=EMAIL, password=PASSWORD, **extra):
    return client.post("/v1/auth/register", json={"email": email, "password": password, **extra})


def sign_in(client, email=EMAIL, password=PASSWORD):
    return client.post("/v1/auth/token", data={"username": email, "password": password})


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def add_invite(db, code="invite-123", expires_in=timedelta(days=7)):
    invite = InviteCode(code_hash=hash_invite_code(code), expires_at=datetime.now(UTC) + expires_in)
    db.add(invite)
    db.flush()
    return invite


# Registration


def test_register_creates_an_account_with_a_lowercase_email(client):
    response = register(client, email="Student@Example.COM")

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == EMAIL
    assert body["timezone"] == "Asia/Baku"
    assert set(body) == {
        "id",
        "email",
        "timezone",
        "report_time",
        "remind_hours_before",
        "telegram_linked",
        "created_at",
    }


def test_register_rejects_an_email_that_is_already_used(client):
    register(client)

    response = register(client, email="STUDENT@example.com")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "email_taken"


def test_register_validates_email_and_password_without_echoing_them(client):
    response = register(client, email="not-an-email", password="short")

    assert response.status_code == 422
    fields = [detail["field"] for detail in response.json()["error"]["details"]]
    assert fields == ["email", "password"]
    assert "short" not in response.text.replace("too_short", "")


def test_closed_registration_refuses_new_accounts(client, settings_env):
    settings_env(registration_mode="closed")

    response = register(client)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "registration_closed"


def test_invite_registration_needs_a_valid_code_that_works_once(client, db, settings_env):
    settings_env(registration_mode="invite")
    invite = add_invite(db)

    assert register(client).status_code == 403
    assert register(client, invite_code="wrong-code").status_code == 403
    created = register(client, invite_code="invite-123")
    reused = register(client, email="friend@example.com", invite_code="invite-123")

    assert created.status_code == 201
    assert reused.status_code == 403
    assert reused.json()["error"]["code"] == "invalid_invite"
    db.refresh(invite)
    assert invite.used_by_id == created.json()["id"]
    assert invite.used_at is not None


def test_expired_invite_is_refused(client, db, settings_env):
    settings_env(registration_mode="invite")
    add_invite(db, expires_in=timedelta(days=-1))

    assert register(client, invite_code="invite-123").status_code == 403


def test_registration_is_rate_limited(client):
    client.app.state.register_limiter = RateLimiter(limit=1, window_seconds=3600)
    register(client)

    response = register(client, email="second@example.com")

    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0


# Sign-in and tokens


def test_sign_in_returns_a_bearer_token_and_sets_session_cookies(client):
    register(client)

    response = sign_in(client, email="Student@Example.com")

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 7 * 24 * 3600
    cookies = {c.split("=", 1)[0]: c.lower() for c in response.headers.get_list("set-cookie")}
    assert {"due_soon_session", "due_soon_csrf"} <= set(cookies)
    assert "httponly" in cookies["due_soon_session"]
    assert "httponly" not in cookies["due_soon_csrf"]
    for cookie in cookies.values():
        assert "secure" in cookie
        assert "samesite=lax" in cookie


def test_wrong_password_and_unknown_email_get_the_same_answer(client):
    register(client)

    wrong_password = sign_in(client, password="wrong-password")
    unknown_email = sign_in(client, email="nobody@example.com")

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()
    assert wrong_password.headers["WWW-Authenticate"] == "Bearer"


def test_sign_in_is_rate_limited(client):
    client.app.state.login_limiter = RateLimiter(limit=2, window_seconds=60)
    register(client)

    attempts = [sign_in(client, password="wrong-password").status_code for _ in range(3)]

    assert attempts == [401, 401, 429]


def test_me_returns_the_user_of_a_bearer_token(client):
    register(client)
    token = sign_in(client).json()["access_token"]
    client.cookies.clear()

    response = client.get("/v1/me", headers=bearer(token))

    assert response.status_code == 200
    assert response.json()["email"] == EMAIL


def test_me_requires_a_valid_unexpired_token(client):
    user_id = register(client).json()["id"]
    secret = get_settings().secret_key.get_secret_value()
    valid = create_access_token(user_id, 0, secret, timedelta(days=1))
    expired = create_access_token(
        user_id, 0, secret, timedelta(days=1), now=datetime.now(UTC) - timedelta(days=2)
    )
    forged = create_access_token(user_id, 0, "another-key-that-is-long-enough!!", timedelta(days=1))

    assert client.get("/v1/me", headers=bearer(valid)).status_code == 200
    assert client.get("/v1/me").json()["error"]["code"] == "not_authenticated"
    for token in ("not-a-token", expired, forged):
        response = client.get("/v1/me", headers=bearer(token))
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "invalid_token"


def test_token_of_a_deleted_user_stops_working(client, db):
    register(client)
    token = sign_in(client).json()["access_token"]
    client.cookies.clear()

    db.execute(delete(User).where(User.email == EMAIL))

    assert client.get("/v1/me", headers=bearer(token)).status_code == 401


# Cookie sessions and CSRF


def test_cookie_session_reads_without_csrf_but_changes_need_the_header(client):
    register(client)
    sign_in(client)

    assert client.get("/v1/me").status_code == 200
    refused = client.delete("/v1/auth/token")
    signed_out = client.delete(
        "/v1/auth/token", headers={"X-CSRF-Token": client.cookies["due_soon_csrf"]}
    )

    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "csrf_failed"
    assert signed_out.status_code == 204
    assert client.get("/v1/me").status_code == 401


def test_sign_out_ends_every_session(client):
    register(client)
    first = sign_in(client).json()["access_token"]
    second = sign_in(client).json()["access_token"]
    client.cookies.clear()

    assert client.delete("/v1/auth/token", headers=bearer(first)).status_code == 204

    assert client.get("/v1/me", headers=bearer(second)).status_code == 401
    new_token = sign_in(client).json()["access_token"]
    assert client.get("/v1/me", headers=bearer(new_token)).status_code == 200
