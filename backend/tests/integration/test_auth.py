"""Login, logout, current user and token validation."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy.orm import Session

from app.auth import create_token
from app.db import get_engine
from app.models import User


def attempt(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_login_returns_token_and_user_without_secrets(client):
    body = attempt(client, "admin@penguwave.io", "Admin#Test1").json()
    assert body["token"]
    assert body["user"] == {"id": "usr-001", "email": "admin@penguwave.io", "role": "admin", "status": "active"}


def test_email_is_case_insensitive(client):
    assert attempt(client, "Admin@PenguWave.io", "Admin#Test1").status_code == 200


def test_every_failed_login_looks_the_same(client, login):
    """Wrong password, unknown email and disabled account must not be distinguishable."""
    admin = login("admin")
    client.patch("/api/users/usr-003", json={"status": "disabled"}, headers=admin)
    failures = [
        attempt(client, "admin@penguwave.io", "wrong"),
        attempt(client, "nobody@penguwave.io", "Admin#Test1"),
        attempt(client, "viewer@penguwave.io", "Viewer#Test1"),
        attempt(client, "' OR 1=1 --", "Admin#Test1"),
    ]
    assert {(r.status_code, r.json()["error"]) for r in failures} == {(401, "Invalid email or password")}


@pytest.mark.parametrize("body", [
    {},
    {"email": "admin@penguwave.io"},
    {"email": "", "password": ""},
    {"email": "admin@penguwave.io", "password": "x" * 129},
    {"email": "admin@penguwave.io", "password": "Admin#Test1", "role": "admin"},  # extra field
])
def test_malformed_login_is_400_with_one_error_shape(client, body):
    response = client.post("/api/auth/login", json=body)
    assert response.status_code == 400
    assert list(response.json()) == ["error"]


def test_invalid_json_is_400(client):
    response = client.post("/api/auth/login", content=b"{not json", headers={"Content-Type": "application/json"})
    assert response.status_code == 400


def test_validation_error_does_not_echo_the_password(client):
    secret = "S3cret!" * 30
    assert secret not in attempt(client, "admin@penguwave.io", secret).text


@pytest.mark.parametrize("header", [
    None, "", "Bearer ", "Bearer undefined", "Bearer not.a.token", "Basic YWRtaW46YWRtaW4=",
])
def test_missing_or_garbage_credentials_are_401(client, header):
    headers = {} if header is None else {"Authorization": header}
    response = client.get("/api/auth/me", headers=headers)
    assert response.status_code == 401
    assert response.json() == {"error": "Authentication required"}


def test_expired_token_is_rejected(client):
    with Session(get_engine()) as db:
        token = create_token(db.get(User, "usr-001"), now=datetime.now(timezone.utc) - timedelta(hours=1))
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


@pytest.mark.parametrize("key, algorithm", [
    ("another-secret-another-secret-another!!", "HS256"),  # forged signature
    (None, "none"),                                        # unsigned token
])
def test_forged_token_is_rejected(client, key, algorithm):
    claims = {"sub": "usr-001", "role": "admin", "ver": 0, "exp": datetime.now(timezone.utc) + timedelta(hours=1)}
    token = jwt.encode(claims, key, algorithm=algorithm)
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_logout_ends_every_token_of_that_user_only(client, login):
    first, second, other = login("analyst"), login("analyst"), login("viewer")
    assert client.post("/api/auth/logout", headers=first).json() == {"message": "Logged out"}
    assert client.get("/api/auth/me", headers=first).status_code == 401
    assert client.get("/api/auth/me", headers=second).status_code == 401
    assert client.get("/api/auth/me", headers=other).status_code == 200


def test_api_docs_are_off_by_default(client):
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 404


def test_cors_allows_only_configured_origins(client):
    def preflight(origin):
        return client.options("/api/events", headers={"Origin": origin, "Access-Control-Request-Method": "GET"})
    assert preflight("http://localhost:8080").headers.get("access-control-allow-origin") == "http://localhost:8080"
    assert "access-control-allow-origin" not in preflight("http://evil.example").headers
