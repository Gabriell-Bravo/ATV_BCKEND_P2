from collections.abc import Generator

from sqlalchemy.orm import Session

from app.core.database import get_db

__all__ = ["get_db", "Session", "get_session"]


def get_session() -> Generator[Session, None, None]:
    yield from get_db()
