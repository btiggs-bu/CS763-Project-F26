# Tool: GitHub Copilot
# Prompt Summary: "Create the Pydantic response schema for application health checks."
# AI Contribution: 100%
# Human Modifications: None
#
# Verification:
# - Manual API testing using Postman

from typing import Literal

from app.schemas.common import Schema


class HealthRead(Schema):
    status: Literal["healthy"]
