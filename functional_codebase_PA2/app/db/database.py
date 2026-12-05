# Tool: GitHub Copilot
# Prompt Summary: "Create SQLAlchemy engine, session, base model, and FastAPI database dependency configuration."
# AI Contribution: 100%
# Human Modifications: None
#
# Verification:
# - Unit tests (test_schema_integration)
# - Manual API/database testing using seed data and Postman

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)


class Base(DeclarativeBase):
    pass


SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
