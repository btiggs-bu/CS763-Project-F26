# Tool: GitHub Copilot
# Prompt Summary: "Create Pydantic request and response schemas for post and comment moderation."
# AI Contribution: 100%
# Human Modifications: None
#
# Verification:
# - Unit tests (test_post_comment_api)
# - Manual API testing using Postman

from datetime import datetime

from pydantic import PositiveInt

from app.schemas.common import Schema
from app.schemas.enums import ModerationStatus


class ModerationStatusUpdate(Schema):
    mod_status: ModerationStatus


class PostModerationResult(Schema):
    post_id: PositiveInt
    mod_status: ModerationStatus
    updated_at: datetime


class CommentModerationResult(Schema):
    comment_id: PositiveInt
    mod_status: ModerationStatus
    updated_at: datetime
