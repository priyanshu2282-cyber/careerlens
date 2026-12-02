from typing import Literal
from pydantic import BaseModel, Field


class ResumeFact(BaseModel):
    category: Literal[
        "technical_skills",
        "education",
        "experience",
        "projects"
    ]

    value: str = Field(min_length=1, max_length=500)
    page: int = Field(ge=1)
    quote: str = Field(min_length=1, max_length=1000)


class AIResumeOutput(BaseModel):
    facts: list[ResumeFact] = Field(max_length=100)

    suitable_roles: list[str] = Field(max_length=10)

    domains: list[str] = Field(max_length=10)


class AnalyzeRequest(BaseModel):
    consent_to_ai_processing: bool