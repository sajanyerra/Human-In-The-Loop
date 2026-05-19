import json
import uuid
from datetime import datetime, timezone

from app.database import get_db
from app.schemas.approvals import ApprovalCreate, ApprovalResponse
from app.services.audit import record_event
from app.services.callbacks import dispatch_callback
from app.services.notifications import dispatch_notifications


def create_approval(data: ApprovalCreate) -> ApprovalResponse:
    approval_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    auto_summarized = 0
    human_summary = data.human_summary
    key_facts = data.key_facts
    act = data.recommended_action.value if hasattr(data.recommended_action, 'value') else data.recommended_action
    risk = data.risk_level.value if hasattr(data.risk_level, 'value') else data.risk_level

    if data.auto_summarize:
        from app.services.summarizer import summarize_payload, SummarizerNotConfigured

        try:
            result = summarize_payload(
                raw_payload=data.raw_payload,
                context=data.source_system or None,
                hints=None,
            )
            if not human_summary:
                human_summary = result.human_summary
            if not key_facts:
                key_facts = result.key_facts
            if act == "review":
                act = result.recommended_action
            if risk == "medium":
                risk = result.risk_level
            auto_summarized = 1
        except SummarizerNotConfigured:
            if not human_summary and not key_facts:
                raise SummarizerNotConfigured(
                    "auto_summarize is true but HITL_SUMMARIZER_ENDPOINT is not configured. "
                    "Provide human_summary/key_facts manually, or set up a summarization endpoint."
                )

    callback_url = data.callback.url if data.callback else None
    callback_method = data.callback.method if data.callback else "POST"
    callback_headers = json.dumps(data.callback.headers) if data.callback else "{}"
    channels = json.dumps([c.value if hasattr(c, 'value') else c for c in data.preferred_channels])
    facts_json = json.dumps(key_facts)
    payload = json.dumps(data.raw_payload)

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO approvals (
            id, title, human_summary, recommended_action, risk_level,
            source_system, external_workflow_id, key_facts, raw_payload,
            callback_url, callback_method, callback_headers, preferred_channels,
            reviewer_hint, created_at, updated_at, expires_at, auto_summarized
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            approval_id, data.title, human_summary, act, risk,
            data.source_system, data.external_workflow_id, facts_json, payload,
            callback_url, callback_method, callback_headers, channels,
            data.reviewer_hint, now, now, data.expires_at, auto_summarized,
        ),
    )
    record_event(approval_id, "created", "system", f"Approval '{data.title}' created", conn=conn)
    conn.commit()
    row = conn.execute("SELECT * FROM approvals WHERE id = ?", (approval_id,)).fetchone()
    conn.close()

    dispatch_notifications(dict(row))

    return _row_to_response(row)


def list_approvals(status=None, source_system=None, risk_level=None) -> list[ApprovalResponse]:
    conn = get_db()
    clauses = []
    params = []

    if status:
        clauses.append("status = ?")
        params.append(status)
    if source_system:
        clauses.append("source_system = ?")
        params.append(source_system)
    if risk_level:
        clauses.append("risk_level = ?")
        params.append(risk_level)

    query = "SELECT * FROM approvals"
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY created_at DESC"

    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [_row_to_response(r) for r in rows]


def get_approval(approval_id: str) -> ApprovalResponse | None:
    conn = get_db()
    row = conn.execute("SELECT * FROM approvals WHERE id = ?", (approval_id,)).fetchone()
    if row is None:
        conn.close()
        return None
    audit_rows = conn.execute(
        "SELECT * FROM audit_events WHERE approval_id = ? ORDER BY created_at ASC",
        (approval_id,),
    ).fetchall()
    conn.close()
    result = _row_to_response(row)
    result["audit_events"] = [dict(r) for r in audit_rows]
    return result


def decide_approval(approval_id: str, decision: str, comment: str | None, decided_by: str) -> ApprovalResponse | None:
    conn = get_db()
    row = conn.execute("SELECT * FROM approvals WHERE id = ?", (approval_id,)).fetchone()
    if row is None:
        conn.close()
        return None
    if row["status"] != "pending":
        conn.close()
        return None

    decided_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    event_type = "approved" if decision == "approved" else "rejected"

    conn.execute(
        "UPDATE approvals SET status = ?, decided_by = ?, decision_comment = ?, decided_at = ?, updated_at = ? WHERE id = ?",
        (decision, decided_by, comment, decided_at, decided_at, approval_id),
    )
    detail = f"Decision: {decision}"
    if comment:
        detail += f". Comment: {comment}"
    record_event(approval_id, event_type, decided_by, detail, conn=conn)
    conn.commit()

    updated = conn.execute("SELECT * FROM approvals WHERE id = ?", (approval_id,)).fetchone()
    updated_dict = dict(updated)

    dispatch_callback(updated_dict, decision, comment, decided_by, decided_at)

    conn.close()
    return _row_to_response(updated)


def _row_to_response(row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "human_summary": row["human_summary"],
        "recommended_action": row["recommended_action"],
        "risk_level": row["risk_level"],
        "source_system": row["source_system"],
        "external_workflow_id": row["external_workflow_id"],
        "status": row["status"],
        "key_facts": row["key_facts"],
        "raw_payload": row["raw_payload"],
        "callback_url": row["callback_url"],
        "callback_method": row["callback_method"] if "callback_method" in row.keys() else "POST",
        "callback_headers": row["callback_headers"] if "callback_headers" in row.keys() else "{}",
        "preferred_channels": row["preferred_channels"],
        "reviewer_hint": row["reviewer_hint"] if "reviewer_hint" in row.keys() else None,
        "decided_by": row["decided_by"] if "decided_by" in row.keys() else None,
        "decision_comment": row["decision_comment"] if "decision_comment" in row.keys() else None,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"] if "updated_at" in row.keys() else row["created_at"],
        "decided_at": row["decided_at"],
        "expires_at": row["expires_at"] if "expires_at" in row.keys() else None,
        "auto_summarized": bool(row["auto_summarized"]) if "auto_summarized" in row.keys() else False,
    }
