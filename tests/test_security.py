from datetime import timedelta

import pytest
from pydantic import ValidationError

from due_soon.core.config import Settings
from due_soon.core.rate_limit import RateLimiter
from due_soon.core.security import (
    create_access_token,
    hash_invite_code,
    hash_password,
    read_access_token,
    verify_password,
)

SECRET = "a-test-secret-key-that-is-long-enough"


def test_passwords_are_hashed_and_verified():
    password_hash = hash_password("correct-horse-battery")

    assert password_hash.startswith("$argon2")
    assert verify_password(password_hash, "correct-horse-battery")
    assert not verify_password(password_hash, "wrong-password")
    assert not verify_password(None, "correct-horse-battery")
    assert not verify_password("not-a-hash", "correct-horse-battery")


def test_token_claims_survive_a_round_trip():
    token = create_access_token(42, 3, SECRET, timedelta(minutes=5))

    claims = read_access_token(token, SECRET)

    assert (claims.user_id, claims.session_version) == (42, 3)
    assert read_access_token(token + "x", SECRET) is None
    assert read_access_token(token, "a-different-secret-key-also-long-enough") is None


def test_invite_codes_are_stored_as_hashes():
    assert hash_invite_code(" invite-123 ") == hash_invite_code("invite-123")
    assert len(hash_invite_code("invite-123")) == 64
    assert "invite-123" not in hash_invite_code("invite-123")


def test_rate_limiter_blocks_until_the_window_passes():
    now = [1000.0]
    limiter = RateLimiter(limit=2, window_seconds=60, clock=lambda: now[0])

    assert limiter.hit("1.2.3.4") is None
    assert limiter.hit("1.2.3.4") is None
    assert limiter.hit("1.2.3.4") == 60
    assert limiter.hit("5.6.7.8") is None
    now[0] += 60
    assert limiter.hit("1.2.3.4") is None


def test_settings_generate_a_temporary_secret_key_in_development(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)

    settings = Settings(app_env="development")

    assert settings.secret_key_is_temporary
    assert len(settings.secret_key.get_secret_value()) >= 32
    assert settings.secret_key.get_secret_value() not in repr(settings)


def test_production_refuses_to_start_without_a_secret_key(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)

    with pytest.raises(ValidationError, match="SECRET_KEY must be set in production"):
        Settings(app_env="production")


@pytest.mark.parametrize("app_env", ["development", "production"])
def test_a_short_secret_key_is_refused_everywhere(app_env):
    with pytest.raises(ValidationError, match="at least 32 characters"):
        Settings(app_env=app_env, secret_key="too-short")


def test_production_accepts_a_strong_secret_key(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "x" * 40)

    settings = Settings(app_env="production")

    assert not settings.secret_key_is_temporary
