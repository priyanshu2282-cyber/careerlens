from pydantic import BaseModel, Field, HttpUrl, StringConstraints
from typing import Annotated

Skill = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]

class JobCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    company: str = Field(min_length=1, max_length=200)
    location: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=24000)
    skills: list[Skill] = Field(default_factory=list, max_length=80)
    experience_level: str | None = Field(default=None, max_length=100)
    employment_type: str | None = Field(default=None, max_length=100)
    apply_url: HttpUrl | None = None

class SemanticRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    limit: int = Field(default=10, ge=1, le=50)
    live_only: bool = False
    consent_to_ai_processing: bool = False

class SaveRequest(BaseModel):
    job_id: int = Field(gt=0)
