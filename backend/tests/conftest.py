"""Test configuration. Values here are throwaway and used only by tests."""

import os

from sqlalchemy.engine import make_url

TEST_DATABASE = "penguwave_test"
# This module can be imported twice, so remember the original URL before replacing it.
_base = os.environ.setdefault("ADMIN_DATABASE_URL", os.environ["DATABASE_URL"])
ADMIN_DATABASE_URL = _base

# Set before the app is imported. Tests never touch the real database.
os.environ.update(
    DATABASE_URL=make_url(_base).set(database=TEST_DATABASE).render_as_string(hide_password=False),
    JWT_SECRET="test-secret-test-secret-test-secret-123",
    CORS_ORIGINS="http://localhost:8080",
    SEED_ADMIN_PASSWORD="Admin#Test1",
    SEED_ANALYST_PASSWORD="Analyst#Test1",
    SEED_VIEWER_PASSWORD="Viewer#Test1",
    ENABLE_DOCS="false",
    # Fixed here, so local overrides in .env cannot change what the tests expect.
    LOGIN_MAX_ATTEMPTS="5",
    LOGIN_IP_MAX_ATTEMPTS="30",
    LOGIN_WINDOW_SECONDS="300",
)
