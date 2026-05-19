import json
import uuid
from datetime import datetime, timezone

import httpx

from app.database import get_db
from app.models import ApprovalCreate, ApprovalResponse, ApprovalStatus


def create_approval(data: ApprovalCreate) -> ApprovalResponse:
    approval_id = str(uuid.uuid4())
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO approvals (id, title, summary, payload, status, callback_url)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (approval_id, data.title, data.summary, data.payload, ApprovalStatus.pending.value, data.callback_url),
    )
    cursor.execute(
        "INSERT INTO audit_events (approval_id, action, detail) VALUES (?, ?, ?)",
        (approval_id, "created", f"Approval '{data.title}' created"),
    )
    conn.commit()
    row = cursor.execute("SELECT * FROM approvals WHERE id = ?", (approval_id,)).fetchone()
    conn.close()
    return _row_to_response(row)


def list_approvals(status: str | None = None) -> list[ApprovalResponse]:
    conn = get_db()
    if status:
        rows = conn.execute("SELECT * FROM approvals WHERE status = ? ORDER BY created_at DESC", (status,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM approvals ORDER BY created_at DESC").fetchall()
    conn.close()
    return [_row_to_response(r) for r in rows]


def get_approval(approval_id: str) -> ApprovalResponse | None:
    conn = get_db()
    row = conn.execute("SELECT * FROM approvals WHERE id = ?", (approval_id,)).fetchone()
    if row is None:
        conn.close()
        return None
    audit_rows = conn.execute(
        "SELECT * FROM audit_events WHERE approval_id = ? ORDER BY created_at ASC", (approval_id,)
    ).fetchall()
    conn.close()
    result = _row_to_response(row)
    result["audit_events"] = [dict(r) for r in audit_rows]
    return result


def decide_approval(approval_id: str, action: str, comment: str | None, decided_by: str) -> ApprovalResponse | None:
    conn = get_db()
    row = conn.execute("SELECT * FROM approvals WHERE id = ?", (approval_id,)).fetchone()
    if row is None:
        conn.close()
        return None
    if row["status"] != ApprovalStatus.pending.value:
        conn.close()
        return None

    new_status = ApprovalStatus.approved.value if action == "approve" else ApprovalStatus.rejected.value
    decided_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn.execute(
        "UPDATE approvals SET status = ?, decided_by = ?, decided_at = ? WHERE id = ?",
        (new_status, decided_by, decided_at, approval_id),
    )
    detail = f"Approval {new_status}"
    if comment:
        detail += f". Comment: {comment}"
    conn.execute(
        "INSERT INTO audit_events (approval_id, action, detail) VALUES (?, ?, ?)",
        (approval_id, action, detail),
    )
    conn.commit()
    updated = conn.execute("SELECT * FROM approvals WHERE id = ?", (approval_id,)).fetchone()

    callback_url = updated["callback_url"]
    if callback_url:
        _fire_callback(conn, approval_id, new_status, updated, decided_by, decided_at, comment, callback_url)

    conn.close()
    return _row_to_response(updated)


def _fire_callback(conn, approval_id, new_status, updated, decided_by, decided_at, comment, callback_url):
    try:
        payload = json.loads(updated["payload"])
    except (json.JSONDecodeError, TypeError):
        payload = {}

    callback_body = {
        "approval_request_id": approval_id,
        "external_workflow_id": payload.get("external_workflow_id", ""),
        "decision": new_status,
        "comment": comment or "",
        "decided_by": decided_by,
        "decided_at": decided_at,
    }

    try:
        with httpx.Client(timeout=10) as client:
            resp = client.post(callback_url, json=callback_body)
            success = resp.is_success
            detail = f"Callback to {callback_url}: HTTP {resp.status_code}"
    except Exception as e:
        success = False
        detail = f"Callback to {callback_url} failed: {e}"

    conn.execute(
        "INSERT INTO audit_events (approval_id, action, detail) VALUES (?, ?, ?)",
        (approval_id, "callback_success" if success else "callback_failure", detail),
    )
    conn.commit()


def _row_to_response(row) -> ApprovalResponse:
    return {
        "id": row["id"],
        "title": row["title"],
        "summary": row["summary"],
        "payload": row["payload"],
        "status": row["status"],
        "callback_url": row["callback_url"],
        "decided_by": row["decided_by"] if "decided_by" in row.keys() else None,
        "created_at": row["created_at"],
        "decided_at": row["decided_at"],
    }
