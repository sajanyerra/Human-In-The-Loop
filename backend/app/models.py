from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ApprovalStatus(str, Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


class ApprovalCreate(BaseModel):
    title: str
    summary: str
    payload: str = Field(default="{}", description="JSON string of arbitrary metadata")
    callback_url: Optional[str] = None


class ApprovalDecision(BaseModel):
    action: str = Field(..., pattern="^(approve|reject)$")
    comment: Optional[str] = None
    decided_by: str = Field(default="local-admin")


class ApprovalResponse(BaseModel):
    id: str
    title: str
    summary: str
    payload: str
    status: ApprovalStatus
    callback_url: Optional[str]
    decided_by: Optional[str] = None
    created_at: str
    decided_at: Optional[str] = None


class AuditEventResponse(BaseModel):
    id: int
    approval_id: str
    action: str
    detail: Optional[str]
    created_at: str


class ApprovalDetail(ApprovalResponse):
    audit_events: list[AuditEventResponse] = []
