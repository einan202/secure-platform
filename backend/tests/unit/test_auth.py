"""app/auth.py: the authentication endpoints."""

import pytest

from app.services.passwords import hash_password


def test_login_with_correct_password_returns_token_and_user(client):
    response = client.post("/api/auth/login", json={"email": "analyst@penguwave.io", "password": "Right#123"})

    assert response.status_code == 200
    assert response.json()["token"]
    assert response.json()["user"] == {"id": "usr-2", "email": "analyst@penguwave.io", "role": "analyst"}


def test_login_with_wrong_password_is_rejected(client):
    response = client.post("/api/auth/login", json={"email": "analyst@penguwave.io", "password": "Wrong#123"})

    assert (response.status_code, response.json()) == (401, {"error": "Invalid email or password"})


def test_logout_confirms_and_revokes_tokens(client, signed_in):
    user = signed_in("analyst")

    response = client.post("/api/auth/logout")

    assert (response.status_code, response.json()) == (200, {"message": "Logged out"})
    assert user.token_version == 1


def test_me_returns_the_current_user(client, signed_in):
    signed_in("admin")

    assert client.get("/api/auth/me").json() == {
        "id": "usr-1", "email": "admin@penguwave.io", "role": "admin", "status": "active"}


@pytest.mark.parametrize("current, new, status", [
    ("Right#123", "Fresh#456", 200),
    ("Wrong#123", "Fresh#456", 400),
    ("Right#123", "weak", 400),
    ("Right#123", "Right#123", 400),
], ids=["accepted", "wrong-current", "weak-new", "same-as-current"])
def test_change_password(client, signed_in, current, new, status):
    user = signed_in("analyst")
    user.password_hash = hash_password("Right#123")

    response = client.post("/api/auth/change-password", json={"currentPassword": current, "newPassword": new})

    assert response.status_code == status


def test_five_bad_passwords_block_even_the_right_one(client):
    def sign_in(password):
        return client.post("/api/auth/login", json={"email": "analyst@penguwave.io", "password": password})

    assert [sign_in("Wrong#123").status_code for _ in range(5)] == [401] * 5
    assert sign_in("Right#123").status_code == 429


def test_five_bad_current_passwords_block_the_change(client, signed_in):
    signed_in("analyst").password_hash = hash_password("Right#123")

    def change(current):
        return client.post("/api/auth/change-password", json={"currentPassword": current, "newPassword": "Fresh#456"})

    assert [change("Wrong#123").status_code for _ in range(5)] == [400] * 5
    assert change("Right#123").status_code == 429


def test_failed_login_log_keeps_an_email_but_not_other_text(client, caplog):
    with caplog.at_level("WARNING", logger="penguwave.security"):
        client.post("/api/auth/login", json={"email": "analyst@penguwave.io", "password": "Wrong#123"})
        client.post("/api/auth/login", json={"email": "Pasted#Secret1!", "password": "Wrong#123"})
        client.post("/api/auth/login", json={"email": "x@y", "password": "Wrong#123"})

    assert "analyst@penguwave.io" in caplog.text
    assert "Pasted#Secret1!" not in caplog.text and "Wrong#123" not in caplog.text
    assert caplog.text.count("<not an email>") == 2
