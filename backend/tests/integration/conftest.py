"""API tests against a real PostgreSQL. Every test starts from freshly seeded tables."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_engine
from app.main import app
from app.models import Base
from app.services.rate_limit import login_limiter
from app.seed import seed
from tests.conftest import ADMIN_DATABASE_URL, TEST_DATABASE

PASSWORDS = {"admin": "Admin#Test1", "analyst": "Analyst#Test1", "viewer": "Viewer#Test1"}


@pytest.fixture(scope="session", autouse=True)
def test_database():
    engine = create_engine(ADMIN_DATABASE_URL, isolation_level="AUTOCOMMIT")
    with engine.connect() as connection:
        if not connection.scalar(text("select 1 from pg_database where datname = :n"), {"n": TEST_DATABASE}):
            connection.execute(text(f"create database {TEST_DATABASE}"))
    engine.dispose()


@pytest.fixture(autouse=True)
def fresh_data(test_database):
    assert get_engine().url.database == TEST_DATABASE  # guard before dropping anything
    login_limiter.clear()
    Base.metadata.drop_all(get_engine())
    Base.metadata.create_all(get_engine())
    with Session(get_engine()) as session:
        seed(session, get_settings())


@pytest.fixture
def client():
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def login(client):
    """login("admin") returns the Authorization header for that seeded user."""
    def _login(role: str) -> dict:
        response = client.post("/api/auth/login",
                               json={"email": f"{role}@penguwave.io", "password": PASSWORDS[role]})
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['token']}"}
    return _login
