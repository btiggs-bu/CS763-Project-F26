# Tool: GitHub Copilot
# AI Contribution: 100%
# Verification: tests/test_security.py

from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PositiveInt,
    field_validator,
    model_validator,
)

PostType = Literal["discussion", "announcement"]
ModerationStatus = Literal["active", "reported", "hidden_by_moderator"]
RestrictionLevel = Literal["inherited", "open", "restricted", "closed"]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class PostCreate(InputModel):
    thread_id: PositiveInt
    post_type: PostType
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=10000)
    author_handle: str | None = Field(default=None, min_length=1, max_length=80)
    restriction_level: RestrictionLevel = "inherited"
    tags: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, values: list[str]) -> list[str]:
        normalized = [value.strip() for value in values]
        if any(not value or len(value) > 40 for value in normalized):
            raise ValueError("tags must contain 1 to 40 non-whitespace characters")
        if len(normalized) != len({tag.casefold() for tag in normalized}):
            raise ValueError("tags must be unique")
        return normalized


class PostUpdate(InputModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = Field(default=None, min_length=1, max_length=10000)
    tags: list[str] | None = Field(default=None, max_length=20)
    restriction_level: RestrictionLevel | None = None

    @model_validator(mode="after")
    def validate_patch(self) -> "PostUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        if any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("Patch fields cannot be null")
        if self.tags is not None:
            PostCreate.validate_tags(self.tags)
        return self


class CommentCreate(InputModel):
    content: str = Field(min_length=1, max_length=5000)
    p_comment_id: PositiveInt | None = None
    author_handle: str | None = Field(default=None, min_length=1, max_length=80)


class CommentUpdate(InputModel):
    content: str = Field(min_length=1, max_length=5000)


class ModerationUpdate(InputModel):
    mod_status: ModerationStatus
    moderation_note: str = Field(min_length=1, max_length=2000)


class PostRead(BaseModel):
    post_id: int
    thread_id: int
    post_type: PostType
    author_sub: str
    author_handle: str
    title: str
    content: str
    tags: list[str]
    restriction_level: RestrictionLevel
    mod_status: ModerationStatus
    moderation_note: str | None = None
    moderator_sub: str | None = None
    created_at: datetime
    updated_at: datetime


class CommentRead(BaseModel):
    comment_id: int
    post_id: int
    p_comment_id: int | None
    author_sub: str
    author_handle: str
    content: str
    mod_status: ModerationStatus
    moderation_note: str | None = None
    moderator_sub: str | None = None
    created_at: datetime
    updated_at: datetime


class PostList(BaseModel):
    count: int
    results: list[PostRead]


class CommentList(BaseModel):
    count: int
    results: list[CommentRead]
