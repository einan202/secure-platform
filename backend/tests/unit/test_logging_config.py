"""app/core/logging_config.py: how log lines are formatted and how logging is set up."""

import json
import logging

import pytest

from app.core.logging_config import JsonFormatter, TextFormatter, printable, request_id_var, setup_logging


@pytest.fixture(autouse=True)
def restore_logging():
    """Each test may reconfigure logging, so put the application's own setup back afterwards."""
    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    setup_logging("INFO", "json")  # also installs the request id on every record
    yield
    root.handlers[:] = handlers
    root.setLevel(level)
    setup_logging("INFO", "json")


def record(message="hello", levelno=logging.INFO, exc_info=None, **extra) -> logging.LogRecord:
    return logging.getLogger("penguwave.test").makeRecord("penguwave.test", levelno, __file__, 1, message, (), exc_info, extra=extra)


def test_json_line_has_time_level_logger_and_message():
    event = json.loads(JsonFormatter().format(record("seed finished", users_added=3)))

    assert (event["level"], event["logger"], event["message"], event["users_added"]) == ("INFO", "penguwave.test", "seed finished", 3)
    assert event["time"].endswith("+00:00") and "T" in event["time"]


def test_request_id_is_in_the_line_only_while_a_request_is_handled():
    token = request_id_var.set("abc123")
    try:
        inside = json.loads(JsonFormatter().format(record()))
    finally:
        request_id_var.reset(token)
    outside = json.loads(JsonFormatter().format(record()))

    assert inside["request_id"] == "abc123"
    assert "request_id" not in outside


def test_a_message_with_line_breaks_stays_one_line():
    line = JsonFormatter().format(record("first\nsecond\r\nthird"))

    assert "\n" not in line and "\r" not in line
    assert json.loads(line)["message"] == "first\nsecond\r\nthird"


def test_an_extra_field_cannot_replace_the_level():
    event = json.loads(JsonFormatter().format(record(level="DEBUG", logger="elsewhere")))

    assert (event["level"], event["logger"]) == ("INFO", "penguwave.test")


def test_uvicorns_colour_codes_are_not_logged():
    event = json.loads(JsonFormatter().format(record("Started", color_message="\x1b[36mStarted\x1b[0m")))

    assert "color_message" not in event and "\x1b" not in json.dumps(event)


def test_values_that_are_not_json_are_written_as_text():
    event = json.loads(JsonFormatter().format(record(address=("10.0.0.1", 80), thing=object)))

    assert event["address"] == ["10.0.0.1", 80] and "object" in event["thing"]


def test_exception_goes_into_the_exception_field_of_the_same_line():
    try:
        raise ValueError("boom")
    except ValueError:
        import sys
        line = JsonFormatter().format(record("failed", logging.ERROR, exc_info=sys.exc_info()))

    assert "\n" not in line
    assert "ValueError: boom" in json.loads(line)["exception"]


def test_text_line_reads_in_order_and_includes_request_id_and_fields():
    token = request_id_var.set("req-1")
    try:
        line = TextFormatter().format(record("request", method="GET", status=200))
    finally:
        request_id_var.reset(token)

    assert line.split()[2:6] == ["INFO", "penguwave.test", "[req-1]", "request"]
    assert line.endswith("method=GET status=200")


def test_text_format_cannot_be_used_to_forge_a_line():
    line = TextFormatter().format(record("request", path="/x\n2026-01-01 00:00:00 ERROR forged"))

    assert "\n" not in line
    assert "\\n" in line


@pytest.mark.parametrize("value, expected", [
    ("plain", "plain"),
    ("a\nb", "a\\nb"),
    ("a\r\nb", "a\\r\\nb"),
    ("nul\x00", "nul\\x00"),
    ("tab\there", "tab\\there"),
    ("x" * 305, "x" * 300 + "…"),
], ids=["plain", "newline", "crlf", "nul", "tab", "too-long"])
def test_printable_escapes_control_characters_and_cuts_long_values(value, expected):
    assert printable(value) == expected


def marked_handlers():
    return [h for h in logging.getLogger().handlers if getattr(h, "_penguwave_handler", False)]


def test_setup_can_run_twice_without_duplicating_output():
    setup_logging("INFO", "json")
    setup_logging("INFO", "json")

    assert len(marked_handlers()) == 1


@pytest.mark.parametrize("fmt, formatter", [("json", JsonFormatter), ("text", TextFormatter)])
def test_setup_picks_the_format_and_level(fmt, formatter):
    setup_logging("WARNING", fmt)

    assert isinstance(marked_handlers()[0].formatter, formatter)
    assert logging.getLogger().level == logging.WARNING


def test_uvicorn_messages_use_our_format_and_its_access_lines_are_replaced():
    setup_logging("INFO", "json")

    assert logging.getLogger("uvicorn.error").propagate and not logging.getLogger("uvicorn.error").handlers
    assert not logging.getLogger("uvicorn.access").propagate
