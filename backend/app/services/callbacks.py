import json

import httpx

from app.services.audit import record_event


def dispatch_callback(row: dict, decision: str, comment: str | None, decided_by: str, decided_at: str):
    url = row["callback_url"]
    if not url:
        return

    method = (row.get("callback_method") or "POST").upper()
    try:
        headers = json.loads(row.get("callback_headers") or "{}")
    except (json.JSONDecodeError, TypeError):
        headers = {}

    try:
        payload_data = json.loads(row["raw_payload"])
    except (json.JSONDecodeError, TypeError):
        payload_data = {}

    body = {
        "approval_request_id": row["id"],
        "external_workflow_id": row["external_workflow_id"],
        "decision": decision,
        "comment": comment or "",
        "decided_by": decided_by,
        "decided_at": decided_at,
        "source_system": row["source_system"],
    }

    try:
        req_method = getattr(httpx, method.lower(), httpx.post)
        with httpx.Client(timeout=10) as client:
            resp = req_method(url, json=body, headers=headers)
            success = resp.is_success
            meta = json.dumps({"http_status": resp.status_code, "url": url})
            detail = f"Callback {method} {url} returned HTTP {resp.status_code}"
    except Exception as e:
        success = False
        meta = json.dumps({"error": str(e), "url": url})
        detail = f"Callback {method} {url} failed: {e}"

    event_type = "callback_success" if success else "callback_failure"
    record_event(
        approval_id=row["id"],
        event_type=event_type,
        actor="system",
        detail=detail,
        metadata=meta,
    )
