from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    """Read from the environment. A missing or weak value stops the process at startup."""

    postgres_user: str
    postgres_password: SecretStr
    postgres_db: str
    postgres_host: str = "db"
    jwt_secret: SecretStr = Field(min_length=32)
    cors_origins: str
    seed_admin_password: SecretStr
    seed_analyst_password: SecretStr
    seed_viewer_password: SecretStr
    events_file: str = "/data/mock_events.json"
    token_minutes: int = 15
    login_max_attempts: int = 5
    login_window_seconds: int = 300
    login_ip_max_attempts: int = 30
    enable_docs: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    log_format: Literal["json", "text"] = "json"  # json for containers, text for reading in a terminal

    @property
    def database_url(self) -> URL:
        """Built from parts, so a password with @, / or # is encoded correctly."""
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            database=self.postgres_db,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
