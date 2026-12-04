from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl, TypeAdapter, field_validator, StringConstraints


class Status(StrEnum):
    NEW = "New"
    REVIEWING = "Reviewing"
    QUALIFIED = "Qualified"
    DISQUALIFIED = "Disqualified"


ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
website_adapter = TypeAdapter(HttpUrl)


class LeadInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    company_name: ShortText
    industry: ShortText | None = None
    website: str | None = Field(default=None, max_length=2083)
    contact_name: ShortText | None = None
    contact_email: EmailStr | None = Field(default=None, max_length=254)
    contact_phone: Annotated[str, StringConstraints(min_length=3, max_length=40, pattern=r"^[0-9+(). /xX-]+$")] | None = None
    description: Annotated[str, StringConstraints(min_length=1, max_length=4000)] | None = None
    status: Status = Status.NEW

    @field_validator("website")
    @classmethod
    def validate_website(cls, value: str | None) -> str | None:
        if value is None:
            return None
        url = website_adapter.validate_python(value)
        if url.username or url.password:
            raise ValueError("Website must not contain credentials")
        return str(url)


class Analysis(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    score: int = Field(strict=True, ge=0, le=100)
    reasoning: str = Field(min_length=1, max_length=1500)
    opportunities: list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=400)]] = Field(max_length=5)


class Stage(StrEnum):
    IDLE = "idle"
    QUEUED = "queued"
    AWAITING = "awaiting"
    READY = "ready"
    ENRICHING = "enriching"
    QUALIFYING = "qualifying"
    DRAFTING = "drafting"
    COMPLETE = "complete"
    FAILED = "failed"


BUSY_STAGES = (Stage.QUEUED, Stage.AWAITING, Stage.READY, Stage.ENRICHING, Stage.QUALIFYING, Stage.DRAFTING)


class Draft(BaseModel):
    subject: str = Field(min_length=1, max_length=180)
    body: str = Field(min_length=1, max_length=2500)


class Lead(LeadInput):
    id: int
    created_at: str
    analysis: Analysis | None = None
    pipeline_stage: Stage = Stage.IDLE
    workflow_error: str | None = None
    attempts: int = 0
    source_id: str | None = None
    sourced_fields: list[str] = Field(default_factory=list)
    draft: Draft | None = None
