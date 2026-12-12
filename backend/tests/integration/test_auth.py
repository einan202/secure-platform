"""Login, logout, current user and token validation."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy.orm import Session

from app.services.tokens import create_token
from app.core.db import get_engine
from app.models import User
from app.services.rate_limit import login_limiter


def attempt(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_login_returns_the_contract_shape(client):
    body = attempt(client, "admin@penguwave.io", "Admin#Test1").json()
    assert body["token"]
    assert body["user"] == {"id": "usr-001", "email": "admin@penguwave.io", "role": "admin"}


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


@pytest.mark.parametrize("email", ["analyst@penguwave.io", "nobody@penguwave.io"], ids=["known", "unknown"])
def test_sixth_failed_login_is_rate_limited(client, email):
    assert [attempt(client, email, "wrong").status_code for _ in range(5)] == [401] * 5
    blocked = attempt(client, email.upper(), "wrong")  # changing the case does not help
    assert (blocked.status_code, blocked.json()) == (429, {"error": "Too many login attempts. Try again later."})
    assert 0 < int(blocked.headers["Retry-After"]) <= 300


def test_blocked_login_rejects_the_right_password_but_not_other_accounts(client):
    for _ in range(5):
        attempt(client, "analyst@penguwave.io", "wrong")
    assert attempt(client, "analyst@penguwave.io", "Analyst#Test1").status_code == 429
    assert attempt(client, "viewer@penguwave.io", "Viewer#Test1").status_code == 200


def test_successful_login_resets_the_count(client):
    for _ in range(2):
        for _ in range(4):
            attempt(client, "analyst@penguwave.io", "wrong")
        assert attempt(client, "analyst@penguwave.io", "Analyst#Test1").status_code == 200


def test_spoofed_forwarded_header_does_not_avoid_the_limit(client):
    for n in range(6):
        response = client.post("/api/auth/login", headers={"X-Forwarded-For": f"9.9.9.{n}"},
                               json={"email": "analyst@penguwave.io", "password": "wrong"})
    assert response.status_code == 429


@pytest.mark.parametrize("path", ["/api/health", "/api/events", "/api/nope"], ids=["ok", "401", "404"])
def test_every_response_has_security_headers(client, path):
    headers = client.get(path).headers
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["Referrer-Policy"] == "no-referrer"
    assert headers["Cache-Control"] == "no-store"
    assert headers["Content-Security-Policy"] == "default-src 'none'; frame-ancestors 'none'"


def test_one_address_trying_many_emails_is_blocked_after_30_failures(client):
    assert {attempt(client, f"user{n}@penguwave.io", "wrong").status_code for n in range(30)} == {401}
    assert attempt(client, "user30@penguwave.io", "wrong").status_code == 429
    assert attempt(client, "admin@penguwave.io", "Admin#Test1").status_code == 429


def test_successful_logins_do_not_count_against_the_address(client):
    assert {attempt(client, "admin@penguwave.io", "Admin#Test1").status_code for _ in range(35)} == {200}


def test_attempts_blocked_for_one_email_do_not_use_up_the_address_cap(client):
    for _ in range(40):
        attempt(client, "analyst@penguwave.io", "wrong")
    assert attempt(client, "viewer@penguwave.io", "Viewer#Test1").status_code == 200


def test_bad_passwords_block_only_until_the_window_passes(client, monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(login_limiter, "_clock", lambda: now[0])
    for _ in range(5):
        attempt(client, "analyst@penguwave.io", "wrong")
    now[0] += 299
    assert attempt(client, "analyst@penguwave.io", "Analyst#Test1").status_code == 429
    now[0] += 1
    assert attempt(client, "analyst@penguwave.io", "Analyst#Test1").status_code == 200
