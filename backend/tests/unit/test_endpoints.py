"""One test per endpoint in docs/api_contract.md, with the database replaced by a fake."""

from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.auth import get_current_user
from app.db import get_db
from app.events import visible_to
from app.main import app
from app.models import Event, User
from app.passwords import hash_password


class Rows(list):
    def all(self):
        return self


class FakeDB:
    def __init__(self, user, event):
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


def user(user_id="usr-2", role="analyst"):
    return User(id=user_id, email=f"{role}@penguwave.io", role=role, status="active",
                password_hash=hash_password("Right#123"), token_version=0)


EVENT = Event(id="evt-1", timestamp=datetime(2025, 2, 18, 14, 32, 1, tzinfo=timezone.utc), severity="HIGH",
              title="t", description="d", asset_hostname="web-01", asset_ip="10.0.0.1",
              source_ip="203.0.113.9", tags=["x"], user_id="usr-2")


@pytest.fixture
def db():
    fake = FakeDB(user(), EVENT)
    app.dependency_overrides[get_db] = lambda: fake
    app.dependency_overrides[get_current_user] = lambda: user("usr-1", "admin")
    yield fake
    app.dependency_overrides.clear()


client = TestClient(app)


def test_post_login(db):
    response = client.post("/api/auth/login", json={"email": "analyst@penguwave.io", "password": "Right#123"})
    assert response.status_code == 200
    assert response.json()["token"]
    assert response.json()["user"] == {"id": "usr-2", "email": "analyst@penguwave.io", "role": "analyst"}


def test_post_logout(db):
    response = client.post("/api/auth/logout")
    assert (response.status_code, response.json()) == (200, {"message": "Logged out"})


def test_get_me(db):
    assert client.get("/api/auth/me").json() == {
        "id": "usr-1", "email": "admin@penguwave.io", "role": "admin", "status": "active"}


def test_get_events(db):
    response = client.get("/api/events")
    assert response.status_code == 200
    assert response.json()[0]["assetIp"] == "10.0.0.1" and response.json()[0]["userId"] == "usr-2"


def test_get_event_by_id(db):
    assert client.get("/api/events/evt-1").json()["timestamp"] == "2025-02-18T14:32:01Z"
    db.event = None
    assert client.get("/api/events/evt-9").json() == {"error": "Event not found"}


def test_get_users(db):
    assert client.get("/api/users").json() == [
        {"id": "usr-2", "email": "analyst@penguwave.io", "role": "analyst", "status": "active"}]


def test_post_users(db):
    response = client.post("/api/users", json={"email": "New@penguwave.io", "password": "Right#123", "role": "viewer"})
    assert response.status_code == 201
    assert response.json()["email"] == "new@penguwave.io" and "password" not in response.text


def test_patch_user(db):
    assert client.patch("/api/users/usr-2", json={"role": "viewer"}).json()["role"] == "viewer"
    assert client.patch("/api/users/nope", json={"role": "viewer"}).json() == {"error": "User not found"}


def test_delete_user(db):
    assert client.delete("/api/users/usr-2").json() == {"message": "User deleted"}
    assert db.deleted == [db.user]


def test_event_query_is_limited_to_the_owner_except_for_admins():
    assert "events.user_id =" in str(visible_to(user(role="analyst")))
    assert "events.user_id =" in str(visible_to(user(role="viewer")))
    assert "events.user_id =" not in str(visible_to(user(role="admin")))
