"""Every route must reject a request without a token, unless it is listed as public.

The routes are read from the app itself, so a new one is covered without editing this file.
"""

import re

import pytest
from fastapi.testclient import TestClient

from app.main import app

PUBLIC = {("POST", "/api/auth/login"), ("GET", "/api/health")}
METHODS = {"get", "post", "put", "patch", "delete"}
ROUTES = {(method.upper(), path) for path, item in app.openapi()["paths"].items() for method in item if method in METHODS}


@pytest.mark.parametrize("method, path", sorted(ROUTES - PUBLIC), ids=lambda value: value)
def test_route_rejects_a_request_without_a_token(method, path):
    response = TestClient(app).request(method, re.sub(r"\{[^}]+\}", "any-id", path))

    assert (response.status_code, response.json()) == (401, {"error": "Authentication required"})


def test_public_list_matches_real_routes():
    """Catches a renamed or removed route left in the list, and an empty route table."""
    assert PUBLIC < ROUTES
