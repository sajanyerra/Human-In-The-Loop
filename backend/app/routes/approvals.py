from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.schemas.approvals import (
    ApprovalCreate,
    ApprovalDetail,
    ApprovalListParams,
    ApprovalResponse,
    DecisionRequest,
    SummarizeRequest,
    SummarizeResponse,
)
from app.services.approvals import create_approval, list_approvals, get_approval, decide_approval
from app.services.summarizer import summarize_payload, SummarizerNotConfigured

router = APIRouter(prefix="/api/approvals", tags=["approvals"])


@router.post("", response_model=ApprovalResponse, status_code=201)
def create(data: ApprovalCreate):
    try:
        return create_approval(data)
    except SummarizerNotConfigured as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("", response_model=list[ApprovalResponse])
def list_requests(
    status: Optional[str] = Query(None, pattern="^(pending|approved|rejected|expired)$"),
    source_system: Optional[str] = None,
    risk_level: Optional[str] = Query(None, pattern="^(low|medium|high)$"),
):
    return list_approvals(status=status, source_system=source_system, risk_level=risk_level)


@router.post("/summarize", response_model=SummarizeResponse)
def summarize(req: SummarizeRequest):
    try:
        result = summarize_payload(
            raw_payload=req.raw_payload,
            context=req.context,
            hints=req.hints,
        )
        return SummarizeResponse(
            human_summary=result.human_summary,
            key_facts=result.key_facts,
            recommended_action=result.recommended_action,
            risk_level=result.risk_level,
        )
    except SummarizerNotConfigured:
        raise HTTPException(
            status_code=501,
            detail="Summarizer is not configured. Set HITL_SUMMARIZER_ENDPOINT.",
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Summarizer error: {e}")


@router.get("/{approval_id}", response_model=ApprovalDetail)
def detail(approval_id: str):
    result = get_approval(approval_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Approval not found")
    return result


@router.post("/{approval_id}/decision", response_model=ApprovalResponse)
def decide(approval_id: str, decision: DecisionRequest):
    result = decide_approval(approval_id, decision.decision, decision.comment, decision.decided_by)
    if result is None:
        row = get_approval(approval_id)
        if row is None:
            raise HTTPException(status_code=404, detail="Approval not found")
        raise HTTPException(status_code=409, detail="Approval has already been decided")
    return result
