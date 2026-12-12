"""Fixtures for unit tests: the API with its database replaced by a fake."""

from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_current_user, get_signed_in_user
from app.core.db import get_db
from app.main import app
from app.models import Event, User
from app.services.passwords import hash_password
from app.services.rate_limit import login_limiter


class Rows(list):
    def all(self):
        return self


class FakeDB:
    """Holds one stored user and one event."""

    def __init__(self, user: User, event: Event):
        self.user, self.event, self.deleted = user, event, []

    def get(self, model, key):
        return self.user if key == self.user.id else None

    def scalar(self, query):
        return self.user if query.column_descriptions[0]["entity"] is User else self.event

    def scalars(self, query):
        return Rows([self.user] if query.column_descriptions[0]["entity"] is User else [self.event])

    def add(self, user):
        user.status, user.token_version = "active", 0  # column defaults a real insert applies

    def delete(self, row):
        self.deleted.append(row)

    def commit(self):
        pass


@pytest.fixture
def make_user():
    def _make(role="analyst", user_id="usr-2", password=None):
        return User(id=user_id, email=f"{role}@penguwave.io", role=role, status="active", token_version=0,
                    must_change_password=False,
                    password_hash=hash_password(password) if password else "")
    return _make


@pytest.fixture
def event():
    return Event(id="evt-1", timestamp=datetime(2025, 2, 18, 14, 32, 1, tzinfo=timezone.utc), severity="HIGH",
                 title="t", description="d", asset_hostname="web-01", asset_ip="10.0.0.1",
                 source_ip="203.0.113.9", tags=["x"], user_id="usr-2")


@pytest.fixture
def db(make_user, event):
    fake = FakeDB(make_user(password="Right#123"), event)
    app.dependency_overrides[get_db] = lambda: fake
    yield fake
    app.dependency_overrides.clear()


@pytest.fixture
def client(db):
    return TestClient(app)


@pytest.fixture
def signed_in(db, make_user):
    """signed_in("viewer") makes requests come from a user with that role."""
    def _signed_in(role):
        user = make_user(role=role, user_id="usr-1")
        app.dependency_overrides[get_current_user] = lambda: user
        app.dependency_overrides[get_signed_in_user] = lambda: user
        return user
    return _signed_in


@pytest.fixture(autouse=True)
def fresh_rate_limit():
    login_limiter.clear()
