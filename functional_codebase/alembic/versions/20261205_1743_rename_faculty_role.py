"""Rename the faculty role to faculty_instructor.

Revision ID: 20261205_1743
Revises: e903d6ff7eed
Create Date: 2026-12-05 17:43:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261205_1743"
down_revision: Union[str, None] = "e903d6ff7eed"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("ck_roles_role_name", "roles", type_="check")
    op.alter_column(
        "roles",
        "role_name",
        existing_type=sa.String(length=16),
        type_=sa.String(length=18),
        existing_nullable=False,
    )
    op.execute(
        sa.text(
            "UPDATE roles SET role_name = 'faculty_instructor' "
            "WHERE role_name = 'faculty'"
        )
    )
    op.create_check_constraint(
        "ck_roles_role_name",
        "roles",
        "role_name IN ('student', 'faculty_instructor', 'admin')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_roles_role_name", "roles", type_="check")
    op.execute(
        sa.text(
            "UPDATE roles SET role_name = 'faculty' "
            "WHERE role_name = 'faculty_instructor'"
        )
    )
    op.alter_column(
        "roles",
        "role_name",
        existing_type=sa.String(length=18),
        type_=sa.String(length=16),
        existing_nullable=False,
    )
    op.create_check_constraint(
        "ck_roles_role_name",
        "roles",
        "role_name IN ('student', 'faculty', 'admin')",
    )
