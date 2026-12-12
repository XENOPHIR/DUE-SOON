"""Application settings read from environment variables (and an optional .env file)."""

import secrets
from functools import lru_cache
from typing import Literal, Self

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    log_level: str = "INFO"
    # SecretStr keeps the database password out of logs and error messages.
    database_url: SecretStr = SecretStr("postgresql+psycopg://due_soon@localhost:5432/due_soon")
    # Signs login tokens. Without it a random key is made at start-up (allowed only in development).
    secret_key: SecretStr = Field(default_factory=lambda: SecretStr(secrets.token_urlsafe(32)))
    token_lifetime_days: int = Field(default=7, ge=1, le=30)
    # open: anyone can register, invite: only with an invite code, closed: nobody can
    registration_mode: Literal["open", "invite", "closed"] = "open"
    # Cookies only over HTTPS; set COOKIE_SECURE=false for local development over plain HTTP
    cookie_secure: bool = True

    @property
    def secret_key_is_temporary(self) -> bool:
        return "secret_key" not in self.model_fields_set

    @model_validator(mode="after")
    def check_secret_key(self) -> Self:
        if len(self.secret_key.get_secret_value()) < 32:
            raise ValueError("SECRET_KEY must be a random string of at least 32 characters")
        if self.app_env == "production" and self.secret_key_is_temporary:
            raise ValueError("SECRET_KEY must be set in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
