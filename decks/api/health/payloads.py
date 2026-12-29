from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """The state of the process."""

    status: Literal["ok"] = Field(default="ok", description="The process serves requests.")
