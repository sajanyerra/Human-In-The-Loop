from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class ApprovalStatus(str, Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    expired = "expired"


class RecommendedAction(str, Enum):
    approve = "approve"
    reject = "reject"
    review = "review"


class RiskLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class Channel(str, Enum):
    ui = "ui"
    slack = "slack"
    teams = "teams"
    email = "email"


class CallbackContract(BaseModel):
    url: str
    method: str = "POST"
    headers: dict[str, str] = Field(default_factory=dict)


class SummarizeRequest(BaseModel):
    raw_payload: dict[str, Any]
    context: Optional[str] = None
    hints: list[str] = Field(default_factory=list)


class SummarizeResponse(BaseModel):
    human_summary: str
    key_facts: list[str]
    recommended_action: str
    risk_level: str


class ApprovalCreate(BaseModel):
    title: str
    human_summary: str = ""
    recommended_action: RecommendedAction = RecommendedAction.review
    risk_level: RiskLevel = RiskLevel.medium
    source_system: str = ""
    external_workflow_id: str = ""
    key_facts: list[str] = Field(default_factory=list)
    raw_payload: dict[str, Any] = Field(default_factory=dict)
    callback: Optional[CallbackContract] = None
    preferred_channels: list[Channel] = Field(default_factory=lambda: [Channel.ui])
    reviewer_hint: Optional[str] = None
    expires_at: Optional[str] = None
    auto_summarize: bool = False


class DecisionRequest(BaseModel):
    decision: str = Field(..., pattern="^(approved|rejected)$")
    comment: Optional[str] = None
    decided_by: str = Field(default="system")


class AuditEventResponse(BaseModel):
    id: int
    approval_id: str
    event_type: str
    actor: Optional[str]
    detail: Optional[str]
    metadata_json: str
    created_at: str


class ApprovalResponse(BaseModel):
    id: str
    title: str
    human_summary: str
    recommended_action: str
    risk_level: str
    source_system: str
    external_workflow_id: str
    status: str
    key_facts: str
    raw_payload: str
    callback_url: Optional[str] = None
    callback_method: str = "POST"
    callback_headers: str = "{}"
    preferred_channels: str = '["ui"]'
    reviewer_hint: Optional[str] = None
    decided_by: Optional[str] = None
    decision_comment: Optional[str] = None
    created_at: str
    updated_at: str
    decided_at: Optional[str] = None
    expires_at: Optional[str] = None
    auto_summarized: bool = False


class ApprovalDetail(ApprovalResponse):
    audit_events: list[AuditEventResponse] = []


class ApprovalListParams(BaseModel):
    status: Optional[ApprovalStatus] = None
    source_system: Optional[str] = None
    risk_level: Optional[RiskLevel] = None
