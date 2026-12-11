"""app/auth.py: the authentication endpoints."""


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
