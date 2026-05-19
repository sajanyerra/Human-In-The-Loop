from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.models import ApprovalCreate, ApprovalDecision, ApprovalResponse, ApprovalDetail
from app.services import create_approval, list_approvals, get_approval, decide_approval

router = APIRouter(prefix="/api/approvals", tags=["approvals"])


@router.post("", response_model=ApprovalResponse, status_code=201)
def create(data: ApprovalCreate):
    return create_approval(data)


@router.get("", response_model=list[ApprovalResponse])
def list_requests(status: Optional[str] = Query(None, pattern="^(pending|approved|rejected)$")):
    return list_approvals(status)


@router.get("/{approval_id}", response_model=ApprovalDetail)
def detail(approval_id: str):
    result = get_approval(approval_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Approval not found")
    return result


@router.post("/{approval_id}/decide", response_model=ApprovalResponse)
def decide(approval_id: str, decision: ApprovalDecision):
    result = decide_approval(approval_id, decision.action, decision.comment, decision.decided_by)
    if result is None:
        raise HTTPException(status_code=404, detail="Approval not found or already decided")
    return result
