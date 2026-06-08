"""Sets up the database engine, session factory, and the base all models inherit from."""
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    """Every ORM model (User, Project, Document, ...) descends from this."""


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: hand a route a session, then make sure it gets closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
