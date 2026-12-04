from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StringEnum(str, Enum):
    def __str__(self) -> str:
        return self.value


class Category(StringEnum):
    CUSTOMER_SUPPORT = "customer_support"
    SALES_INQUIRY = "sales_inquiry"
    INVOICE_PAYMENT = "invoice_payment"
    COMPLAINT = "complaint"
    APPOINTMENT = "appointment"
    TECHNICAL_ISSUE = "technical_issue"
    SPAM = "spam"
    GENERAL_INQUIRY = "general_inquiry"


class Priority(StringEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class Sentiment(StringEnum):
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    POSITIVE = "positive"
    MIXED = "mixed"


class ProcessingStatus(StringEnum):
    RECEIVED = "received"
    PROCESSING = "processing"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    ESCALATED = "escalated"
    SENT = "sent"
    FAILED = "failed"
    DELIVERY_UNKNOWN = "delivery_unknown"


class ApprovalStatus(StringEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    ESCALATED = "escalated"
    NOT_APPLICABLE = "not_applicable"


class Entity(BaseModel):
    type: str = Field(min_length=1, max_length=50)
    value: str = Field(min_length=1, max_length=200)


class Classification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Category
    priority: Priority
    sentiment: Sentiment
    language: str = Field(pattern=r"^[a-z]{2}$")
    summary: str = Field(min_length=1, max_length=600)
    relevant_entities: list[Entity] = Field(default_factory=list, max_length=20)
    suggested_action: str = Field(min_length=1, max_length=600)
    draft_reply: str = Field(max_length=5000)


class EmailIngest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_message_id: str = Field(min_length=1, max_length=255)
    sender: str = Field(min_length=1, max_length=320)
    subject: str = Field(default="", max_length=998)
    body: str = Field(default="", max_length=100_000)
    received_at: Optional[datetime] = None

    @field_validator("sender")
    @classmethod
    def sender_must_be_address_like(cls, value: str) -> str:
        if "@" not in value or any(c in value for c in "\r\n"):
            raise ValueError("sender must contain a safe email address")
        return value.strip()


class DecisionRequest(BaseModel):
    draft_response: Optional[str] = Field(default=None, max_length=5000)
    actor: str = Field(default="local-reviewer", min_length=1, max_length=100)
    reason: Optional[str] = Field(default=None, max_length=1000)


class EmailRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_message_id: str
    sender: str
    subject: str
    body: str
    received_at: str
    category: Optional[Category] = None
    priority: Optional[Priority] = None
    sentiment: Optional[Sentiment] = None
    language: Optional[str] = None
    department: Optional[str] = None
    summary: Optional[str] = None
    suggested_action: Optional[str] = None
    entities: list[dict[str, Any]] = Field(default_factory=list)
    draft_response: Optional[str] = None
    processing_status: ProcessingStatus
    approval_status: ApprovalStatus
    model_name: Optional[str] = None
    is_mock: bool = False
    processing_latency_ms: Optional[float] = None
    error_info: Optional[str] = None
    sent_at: Optional[str] = None
    created_at: str
    updated_at: str
