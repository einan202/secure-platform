from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Read from the environment. A missing or weak value stops the process at startup."""

    database_url: SecretStr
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


@lru_cache
def get_settings() -> Settings:
    return Settings()
