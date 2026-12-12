"""app/core/request_logging.py: the request log line, the request id and what must never be logged."""

import asyncio
import logging
import re

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.core.logging_config import JsonFormatter, request_id_var
from app.main import app

HEX_ID = re.compile(r"[0-9a-f]{32}")


def request_records(caplog) -> list[logging.LogRecord]:
    """The one summary line per request (the same logger also reports unhandled errors)."""
    return [r for r in caplog.records if r.name == "penguwave.request" and r.getMessage() == "request"]


def test_each_request_gets_one_line_with_what_a_log_reader_needs(client, caplog):
    with caplog.at_level(logging.INFO):
        response = client.get("/api/events")  # 401 without a token, so no database is needed

    (record,) = request_records(caplog)
    assert (record.method, record.path, record.status, record.client) == ("GET", "/api/events", 401, "testclient")
    assert record.levelno == logging.INFO and record.duration_ms >= 0
    assert record.request_id == response.headers["X-Request-ID"]


def test_the_health_check_is_only_logged_when_debugging(client, caplog):
    with caplog.at_level(logging.INFO):
        client.get("/api/health")
    assert request_records(caplog) == []

    with caplog.at_level(logging.DEBUG):
        client.get("/api/health")
    assert [r.levelno for r in request_records(caplog)] == [logging.DEBUG]


def test_a_request_id_is_made_up_when_the_caller_sends_none(client):
    assert HEX_ID.fullmatch(client.get("/api/health").headers["X-Request-ID"])


def test_a_plain_request_id_from_the_proxy_is_kept(client, caplog):
    with caplog.at_level(logging.INFO):
        response = client.get("/api/events", headers={"X-Request-ID": "proxy-7f3a.9"})

    assert response.headers["X-Request-ID"] == "proxy-7f3a.9"
    assert request_records(caplog)[0].request_id == "proxy-7f3a.9"


@pytest.mark.parametrize("sent", ["has spaces", "semi;colon", "x" * 65, "<script>"], ids=["spaces", "semicolon", "too-long", "markup"])
def test_an_unsafe_request_id_is_replaced(client, sent):
    returned = client.get("/api/health", headers={"X-Request-ID": sent}).headers["X-Request-ID"]

    assert HEX_ID.fullmatch(returned)


def test_secrets_in_the_url_headers_and_body_never_reach_the_log(client, caplog):
    with caplog.at_level(logging.DEBUG):
        client.get("/api/events?token=QUERYSECRET", headers={"Authorization": "Bearer HEADERSECRET"})
        client.post("/api/auth/login", json={"email": "analyst@penguwave.io", "password": "BODYSECRET#1"})

    # Only our own loggers: the test client logs its own requests, URL included, which the app never does.
    lines = "\n".join(JsonFormatter().format(r) for r in caplog.records if r.name.startswith("penguwave"))
    for secret in ("QUERYSECRET", "HEADERSECRET", "BODYSECRET"):
        assert secret not in lines
    assert "/api/events" in lines


def call_app_directly(path: str) -> None:
    """The test client strips line breaks from URLs. uvicorn does not, so build the request by hand."""
    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        pass

    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "GET", "scheme": "http",
        "path": path, "raw_path": path.encode(), "query_string": b"", "root_path": "", "headers": [],
        "client": ("203.0.113.5", 51000), "server": ("testserver", 80),
    }
    asyncio.run(app(scope, receive, send))


def test_a_path_with_a_line_break_cannot_forge_a_log_line(caplog):
    with caplog.at_level(logging.INFO):
        call_app_directly("/api/events\n2026-01-01 00:00:00 ERROR forged line")

    (record,) = request_records(caplog)
    assert "\n" not in record.path and "\\n" in record.path
    assert "\n" not in JsonFormatter().format(record)
    assert record.client == "203.0.113.5"


def test_security_warnings_carry_the_request_id_of_the_request_that_caused_them(client, caplog):
    with caplog.at_level(logging.INFO):
        response = client.post("/api/auth/login", json={"email": "analyst@penguwave.io", "password": "Wrong#123"})

    warning = next(r for r in caplog.records if r.name == "penguwave.security")
    assert warning.request_id == response.headers["X-Request-ID"]
    assert request_records(caplog)[0].request_id == warning.request_id


def test_the_request_id_does_not_leak_into_the_next_request(client):
    client.get("/api/health")

    assert request_id_var.get() is None


def test_an_unexpected_error_is_logged_with_its_traceback_and_the_client_sees_nothing_of_it(db, caplog):
    def explode():
        raise RuntimeError("database password is hunter2")

    app.dependency_overrides[get_current_user] = explode
    with caplog.at_level(logging.INFO):
        response = TestClient(app, raise_server_exceptions=False).get("/api/events")

    assert (response.status_code, response.json()) == (500, {"error": "Server error"})
    assert "hunter2" not in response.text
    failure = next(r for r in caplog.records if r.getMessage() == "unhandled error")
    assert failure.exc_info and "hunter2" in JsonFormatter().format(failure)  # kept in the log for the operator
    (record,) = request_records(caplog)
    assert (record.status, record.levelno) == (500, logging.ERROR)
    assert record.request_id == failure.request_id == response.headers.get("X-Request-ID", record.request_id)
