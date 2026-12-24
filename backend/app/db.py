"""Database engine and session helper."""

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import DataError, IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.errors import DomainError
from app.observability import log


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
    """One unit of work: commits when the block ends, rolls back if it raises.

    REST and MCP both come through here, so both report the database problems a caller can act on.
    """
    try:
        with Session(get_engine(), expire_on_commit=False) as session, session.begin():
            yield session
    except DataError as error:  # for example a NUL character, which PostgreSQL cannot store
        raise DomainError("INVALID_INPUT", "That contains characters we can't store.", 422) from error
    except IntegrityError as error:  # two requests raced, for example two sign-ups with one email
        raise DomainError("CONFLICT", "Something changed at the same moment. Try again.") from error
    except OperationalError as error:
        log.exception("database_unavailable")
        raise DomainError("UNAVAILABLE", "Twiggy is waking up. Try again in a few seconds.", 503) from error
