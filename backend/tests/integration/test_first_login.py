"""An admin-created user must choose their own strong password before anything else."""

import pytest

TEMPORARY, CHOSEN = "Temp#12345", "Chosen#456"
EMAIL = "first@penguwave.io"


def sign_in(client, password=TEMPORARY):
    return client.post("/api/auth/login", json={"email": EMAIL, "password": password})


def bearer(response):
    return {"Authorization": f"Bearer {response.json()['token']}"}


def change(client, headers, current=TEMPORARY, new=CHOSEN):
    return client.post("/api/auth/change-password", headers=headers,
                       json={"currentPassword": current, "newPassword": new})


@pytest.fixture
def new_user(client, login):
    """new_user("admin") creates an account with a temporary password and signs it in."""
    def _create(role="viewer"):
        body = {"email": EMAIL, "password": TEMPORARY, "role": role}
        assert client.post("/api/users", json=body, headers=login("admin")).status_code == 201
        return sign_in(client)
    return _create


def test_login_and_me_say_the_password_must_change(client, new_user):
    response = new_user()
    assert response.json()["user"]["mustChangePassword"] is True
    assert client.get("/api/auth/me", headers=bearer(response)).json()["mustChangePassword"] is True


@pytest.mark.parametrize("method, path", [
    ("get", "/api/events"), ("get", "/api/events/evt-001"), ("get", "/api/users"),
    ("post", "/api/users"), ("delete", "/api/users/usr-003"),
])
def test_nothing_else_is_allowed_first_even_for_an_admin(client, new_user, method, path):
    headers = bearer(new_user("admin"))
    response = client.request(method, path, headers=headers,
                              json={"email": "x@penguwave.io", "password": CHOSEN, "role": "admin"}
                              if method == "post" else None)
    assert (response.status_code, response.json()) == (403, {"error": "Password change required"})


def test_logout_still_works(client, new_user):
    assert client.post("/api/auth/logout", headers=bearer(new_user())).status_code == 200


def test_after_the_change_access_is_normal_and_old_credentials_stop(client, new_user):
    old = bearer(new_user())
    response = change(client, old)
    assert response.status_code == 200 and "mustChangePassword" not in response.json()["user"]
    assert client.get("/api/events", headers=bearer(response)).status_code == 200
    assert client.get("/api/auth/me", headers=old).status_code == 401
    assert sign_in(client, TEMPORARY).status_code == 401
    assert sign_in(client, CHOSEN).status_code == 200


@pytest.mark.parametrize("new", ["abc", "alllowercase1#", "NoNumber#here", "NoSpecial123", TEMPORARY],
                         ids=["too-short", "no-uppercase", "no-number", "no-special", "same-as-temporary"])
def test_a_weak_or_unchanged_password_is_refused(client, new_user, new):
    headers = bearer(new_user())
    response = change(client, headers, new=new)
    assert response.status_code == 400 and new not in response.text
    assert client.get("/api/events", headers=headers).status_code == 403


def test_guessing_the_current_password_is_limited(client, new_user):
    headers = bearer(new_user())
    assert [change(client, headers, current="Wrong#123").status_code for _ in range(6)] == [400] * 5 + [429]


def test_change_requires_a_token(client):
    assert change(client, {}).status_code == 401


def test_seeded_users_are_not_forced_to_change(client, login):
    assert "mustChangePassword" not in client.get("/api/auth/me", headers=login("viewer")).json()


def test_a_blocked_change_keeps_the_session_and_the_temporary_password(client, new_user):
    headers = bearer(new_user())
    for _ in range(5):
        change(client, headers, current="Wrong#123")
    assert change(client, headers).status_code == 429  # even with the right current password
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    assert sign_in(client).status_code == 200  # nothing was changed
