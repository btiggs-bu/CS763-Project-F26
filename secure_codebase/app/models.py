# Tool: GitHub Copilot
# AI Contribution: 100%
# Verification: tests/test_security.py

from datetime import datetime, timezone

from sqlalchemy import DateTime, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)  # noqa: UP017 - retain Python 3.10 compatibility.


class Post(Base):
    __tablename__ = "posts"
    __table_args__ = (
        Index("ix_posts_thread_status_created", "thread_id", "mod_status", "created_at"),
        Index("ix_posts_author_sub", "author_sub"),
    )

    post_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    thread_id: Mapped[int] = mapped_column(Integer, nullable=False)
    post_type: Mapped[str] = mapped_column(String(20), nullable=False)
    author_sub: Mapped[str] = mapped_column(String(200), nullable=False)
    author_handle: Mapped[str] = mapped_column(String(80), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    tags_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    restriction_level: Mapped[str] = mapped_column(String(20), nullable=False, default="inherited")
    mod_status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    moderation_note_enc: Mapped[str | None] = mapped_column(Text, nullable=True)
    moderator_sub: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Comment(Base):
    __tablename__ = "comments"
    __table_args__ = (
        Index("ix_comments_post_status_created", "post_id", "mod_status", "created_at"),
        Index("ix_comments_author_sub", "author_sub"),
    )

    comment_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    post_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    p_comment_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    author_sub: Mapped[str] = mapped_column(String(200), nullable=False)
    author_handle: Mapped[str] = mapped_column(String(80), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    mod_status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    moderation_note_enc: Mapped[str | None] = mapped_column(Text, nullable=True)
    moderator_sub: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
