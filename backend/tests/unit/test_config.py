"""app/config.py: the database address is built from parts."""

import pytest
from pydantic import ValidationError
from sqlalchemy.engine import make_url

from app.core.config import Settings


def settings_with(password: str, **overrides) -> Settings:
    return Settings(
        postgres_user="app", postgres_password=password, postgres_db="appdb", postgres_host="db",
        jwt_secret="x" * 32, cors_origins="http://localhost:8088",
        seed_admin_password="Admin#Test1", seed_analyst_password="Analyst#Test1", seed_viewer_password="Viewer#Test1",
        **overrides,
    )


@pytest.mark.parametrize("password", ["plain123", "p@ss", "a/b", "c:d", "e#f", "g?h=i", "j k", "100%", "p@ss/w:rd#1?x=y"],
                         ids=["plain", "at", "slash", "colon", "hash", "query", "space", "percent", "mixed"])
def test_any_password_character_reaches_the_database_driver_unchanged(password):
    url = settings_with(password).database_url

    assert (url.username, url.password, url.host, url.port, url.database) == ("app", password, "db", None, "appdb")
    # What is shown or logged is encoded, so it also reads back correctly.
    assert make_url(url.render_as_string(hide_password=False)).password == password


def test_logging_defaults_suit_containers():
    settings = settings_with("plain123")

    assert (settings.log_level, settings.log_format) == ("INFO", "json")


@pytest.mark.parametrize("overrides", [{"log_level": "LOUD"}, {"log_level": "info"}, {"log_format": "xml"}], ids=["level", "lowercase-level", "format"])
def test_unknown_logging_settings_stop_the_app_at_startup(overrides):
    with pytest.raises(ValidationError):
        settings_with("plain123", **overrides)
