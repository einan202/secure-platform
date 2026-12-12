"""One log line per request, and a request id that follows the request through the logs."""

import logging
import re
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response

from .logging_config import printable, request_id_var

log = logging.getLogger("penguwave.request")
# An id from the caller is only trusted if it is short and plain, so it cannot flood or forge log lines.
_SAFE_REQUEST_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")
_QUIET_PATHS = {"/api/health"}


async def request_logging(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
    incoming = request.headers.get("x-request-id", "")
    request_id = incoming if _SAFE_REQUEST_ID.fullmatch(incoming) else uuid.uuid4().hex
    token = request_id_var.set(request_id)
    started = time.perf_counter()
    status = 500
    # request.url.path silently drops line breaks; the scope holds the path as it was requested.
    path = request.scope["path"]
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    except Exception:
        # The traceback stays in the log; the client only gets the generic error.
        log.error("unhandled error", exc_info=True)
        raise
    finally:
        level = logging.DEBUG if path in _QUIET_PATHS else logging.ERROR if status >= 500 else logging.INFO
        log.log(
            level,
            "request",
            extra={
                "method": request.method,
                "path": printable(path),  # never the query string, headers or body
                "status": status,
                "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                "client": request.client.host if request.client else None,
            },
        )
        request_id_var.reset(token)
