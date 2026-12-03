from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing import Annotated, Literal


class ChatRequest(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    consent_to_ai_processing: bool = False


class ToolArgs(BaseModel):
    model_config = ConfigDict(extra='forbid')


class NoArgs(ToolArgs):
    pass


class SearchArgs(ToolArgs):
    query: str = Field(min_length=2, max_length=500)
    location: str | None = Field(default=None, max_length=200)
    live_only: bool = True
    limit: int = Field(default=5, ge=1, le=8)
    internship_only: bool = False
    role_family: Literal[
        "software_engineering",
        "backend",
        "ai_ml"
    ] | None = None


class RecommendArgs(ToolArgs):
    location: str | None = Field(default=None, max_length=200)
    live_only: bool = True
    limit: int = Field(default=5, ge=1, le=8)
    internship_only: bool = False
    role_family: Literal[
        "software_engineering",
        "backend",
        "ai_ml"
    ] | None = None

    target_query: str = Field(
        default="",
        max_length=500
    )


class BrowseArgs(RecommendArgs):
    title: str | None = Field(default=None, max_length=200)


class JobArgs(ToolArgs):
    job_id: int = Field(gt=0)


class CompareArgs(ToolArgs):
    job_ids: list[Annotated[int, Field(gt=0)]] = Field(min_length=2, max_length=4)
