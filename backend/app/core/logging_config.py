"""Logging for containers: one event per line on stdout, as JSON (the default) or as readable text.

Every record also carries the id of the request being handled, so all the lines one request
produced, including security warnings, can be found together.
"""

import contextvars
import json
import logging
import re
import sys
from datetime import datetime, timezone
from typing import Any

# The id of the request in progress. Set by the request logging middleware.
request_id_var: contextvars.ContextVar[str | None] = contextvars.ContextVar("request_id", default=None)

_HANDLER_MARK = "_penguwave_handler"
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")
# Attributes every LogRecord has. Anything else was passed with `extra=` and is logged as a field.
# color_message is uvicorn's copy of its messages with terminal colour codes, which a log does not need.
_STANDARD_FIELDS = frozenset(logging.makeLogRecord({}).__dict__) | {
    "message", "asctime", "request_id", "taskName", "color_message",
}


def printable(value: object, limit: int = 300) -> str:
    """Text that is safe on one log line: control characters such as line breaks are escaped, long values cut."""
    text = _CONTROL_CHARACTERS.sub(lambda match: match.group().encode("unicode_escape").decode(), str(value))
    return text if len(text) <= limit else text[:limit] + "…"


def _extra_fields(record: logging.LogRecord) -> dict[str, Any]:
    return {k: v for k, v in record.__dict__.items() if k not in _STANDARD_FIELDS and not k.startswith("_")}


def _timestamp(record: logging.LogRecord) -> datetime:
    return datetime.fromtimestamp(record.created, timezone.utc)


class JsonFormatter(logging.Formatter):
    """One JSON object per line. JSON escaping keeps a value from ever starting a second line."""

    def format(self, record: logging.LogRecord) -> str:
        event: dict[str, Any] = {
            "time": _timestamp(record).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        request_id = getattr(record, "request_id", None)
        if request_id:
            event["request_id"] = request_id
        for key, value in _extra_fields(record).items():
            event.setdefault(key, value)  # a field can never replace the ones above
        if record.exc_info:
            event["exception"] = self.formatException(record.exc_info)
        return json.dumps(event, default=str, ensure_ascii=False)


class TextFormatter(logging.Formatter):
    """Readable single lines for local development. Fields are escaped so a value cannot forge a line."""

    def format(self, record: logging.LogRecord) -> str:
        parts = [_timestamp(record).strftime("%Y-%m-%d %H:%M:%S"), f"{record.levelname:<7}", record.name]
        request_id = getattr(record, "request_id", None)
        if request_id:
            parts.append(f"[{request_id}]")
        parts.append(printable(record.getMessage(), limit=2000))
        parts += [f"{key}={printable(value)}" for key, value in _extra_fields(record).items()]
        line = " ".join(parts)
        return line + "\n" + self.formatException(record.exc_info) if record.exc_info else line


def _install_request_id_factory() -> None:
    """Gives every record a request_id attribute, whichever logger or handler it goes through."""
    current = logging.getLogRecordFactory()
    if getattr(current, "_adds_request_id", False):
        return

    def factory(*args: Any, **kwargs: Any) -> logging.LogRecord:
        record = current(*args, **kwargs)
        record.request_id = request_id_var.get()
        return record

    factory._adds_request_id = True  # type: ignore[attr-defined]
    logging.setLogRecordFactory(factory)


def setup_logging(level: str = "INFO", fmt: str = "json") -> None:
    """Sends all logs, including uvicorn's, to stdout in one format. Safe to call more than once."""
    _install_request_id_factory()
    root = logging.getLogger()
    for handler in [h for h in root.handlers if getattr(h, _HANDLER_MARK, False)]:
        root.removeHandler(handler)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter() if fmt == "json" else TextFormatter())
    setattr(handler, _HANDLER_MARK, True)
    root.addHandler(handler)
    root.setLevel(level)

    # uvicorn prints in its own format unless its loggers are routed through ours.
    for name in ("uvicorn", "uvicorn.error"):
        server_logger = logging.getLogger(name)
        server_logger.handlers.clear()
        server_logger.propagate = True
    # Its access lines are replaced by the request log, which also has timing and the request id.
    access_logger = logging.getLogger("uvicorn.access")
    access_logger.handlers.clear()
    access_logger.propagate = False
