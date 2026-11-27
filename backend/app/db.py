"""Database connection setup.

`engine` = the connection pool to Postgres.
`SessionLocal` = a factory that hands out one "conversation" with the DB per request.
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

engine = create_engine(get_settings().database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: open a session for the request, always close it after."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
