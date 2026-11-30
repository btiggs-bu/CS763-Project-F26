# Tool: GitHub Copilot
# Prompt Summary: "Implement role lookup and role assignment repository operations."
# AI Contribution: 100%
# Human Modifications: None
#
# Verification:
# - Unit tests (test_user_thread_repositories)
# - Manual API testing using Postman

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import RoleName
from app.models.user import Role
from app.repositories.base import BaseRepository


class RoleRepository(BaseRepository[Role]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, Role)

    def get_by_names(self, role_names: Sequence[RoleName]) -> list[Role]:
        if not role_names:
            return []
        statement = select(Role).where(Role.role_name.in_(role_names))
        return list(self.session.scalars(statement).all())
