"""Test configuration. Values here are throwaway and used only by tests."""

import os

from sqlalchemy.engine import URL

TEST_DATABASE = "penguwave_test"
# This module can be imported twice, so remember the real database name before replacing it.
_real_db = os.environ.setdefault("ADMIN_POSTGRES_DB", os.environ["POSTGRES_DB"])
ADMIN_DATABASE_URL = URL.create(
    "postgresql+psycopg",
    username=os.environ["POSTGRES_USER"],
    password=os.environ["POSTGRES_PASSWORD"],
    host=os.environ.get("POSTGRES_HOST", "db"),
    database=_real_db,
)

# Set before the app is imported. Tests never touch the real database.
os.environ.update(
    POSTGRES_DB=TEST_DATABASE,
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
