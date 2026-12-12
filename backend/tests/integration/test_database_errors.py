"""A database error must not carry the values of the query that caused it into the logs."""

import logging

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core.db import get_engine
from app.core.logging_config import JsonFormatter


SECRET = "SECRET-PARAMETER-VALUE"


def failing_query(value: str) -> None:
    # The value comes in as an argument: a traceback prints source lines, so a literal here would show up in it.
    with get_engine().connect() as connection:
        connection.execute(text("select 1/0 where :value = 'x'"), {"value": value})


def test_the_error_text_has_no_query_values_but_still_says_what_went_wrong():
    with pytest.raises(DBAPIError) as caught:
        failing_query(SECRET)

    assert SECRET not in str(caught.value)
    assert "division by zero" in str(caught.value)


def test_the_logged_traceback_of_such_an_error_has_no_query_values():
    record = logging.getLogger("penguwave.request").makeRecord("penguwave.request", logging.ERROR, __file__, 1, "unhandled error", (), None)
    try:
        failing_query(SECRET)
    except DBAPIError:
        import sys
        record.exc_info = sys.exc_info()

    assert SECRET not in JsonFormatter().format(record)
