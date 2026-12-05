# Tool: GitHub Copilot
# Prompt Summary: "Create reusable SQLAlchemy timestamp and primary-key mixins."
# AI Contribution: 100%
# Human Modifications: None
#
# Verification:
# - Unit tests (test_schema_integration)
# - Manual database testing using seed data and Postman

from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import Mapped, mapped_column


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
