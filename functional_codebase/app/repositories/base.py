# Tool: GitHub Copilot
# Prompt Summary: "Create reusable SQLAlchemy repository primitives for database CRUD operations."
# AI Contribution: 100%
# Human Modifications: None
#
# Verification:
# - Unit tests (test_user_thread_repositories)
# - Manual API testing using Postman

from typing import Generic, TypeVar

from sqlalchemy.orm import Session

from app.db.database import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    def __init__(self, session: Session, model: type[ModelT]) -> None:
        self.session = session
        self.model = model

    def get_by_id(self, entity_id: int) -> ModelT | None:
        return self.session.get(self.model, entity_id)

    def add(self, entity: ModelT) -> ModelT:
        self.session.add(entity)
        self.session.flush()
        return entity

    def delete(self, entity: ModelT) -> None:
        self.session.delete(entity)
        self.session.flush()
