from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from .config import get_settings


@lru_cache
def get_engine() -> Engine:
    # hide_parameters keeps query values (emails, password hashes) out of database error messages,
    # which the request log writes when a request fails unexpectedly.
    return create_engine(get_settings().database_url, pool_pre_ping=True, hide_parameters=True)


def get_db() -> Iterator[Session]:
    with Session(get_engine()) as session:
        yield session
