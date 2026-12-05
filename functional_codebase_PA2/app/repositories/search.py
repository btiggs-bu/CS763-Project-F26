# Tool: GitHub Copilot
# Prompt Summary: "Implement reusable database search filtering for API list operations."
# AI Contribution: 100%
# Human Modifications: None
#
# Verification:
# - Unit tests (test_content_repositories)
# - Manual API/database testing using seed data and Postman

from collections.abc import Sequence

from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement


def full_text_filter(
    session: Session,
    columns: Sequence[ColumnElement[str]],
    keyword: str,
) -> ColumnElement[bool]:
    if session.get_bind().dialect.name == "postgresql":
        document = func.to_tsvector("english", func.concat_ws(" ", *columns))
        return document.bool_op("@@")(func.plainto_tsquery("english", keyword))

    pattern = f"%{keyword}%"
    return or_(*(column.ilike(pattern) for column in columns))
