"""Database engine and session helper."""

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.config import get_settings


@lru_cache
def get_engine() -> Engine:
    return create_engine(
        get_settings().sqlalchemy_url,
        # Replaces connections a hosted Postgres closed while we were idle.
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        pool_recycle=300,
        # Prepared statements belong to one server connection; a pooler such as Neon's may switch it.
        connect_args={"prepare_threshold": None},
    )


@contextmanager
def transaction() -> Iterator[Session]:
    """One unit of work: commits when the block ends, rolls back if it raises."""
    with Session(get_engine(), expire_on_commit=False) as session, session.begin():
        yield session
