"""Application settings read from environment variables (and an optional .env file)."""

from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    log_level: str = "INFO"
    # SecretStr keeps the database password out of logs and error messages.
    database_url: SecretStr = SecretStr("postgresql+psycopg://due_soon@localhost:5432/due_soon")


@lru_cache
def get_settings() -> Settings:
    return Settings()
