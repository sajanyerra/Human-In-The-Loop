"""
HITL Approval Layer — Python Client

Usage:
    from hitl_client import HITLClient

    client = HITLClient(base_url="http://localhost:8000")

    approval = client.create_approval(
        title="Refund for order 123",
        raw_payload={"amount": 50, "currency": "EUR", "order_id": 123},
        human_summary="Customer requested a €50 refund.",
        risk_level="low",
        recommended_action="approve",
        callback_url="http://localhost:9000/resume",
    )

    # or with auto-summarization:
    approval = client.create_approval(
        title="Refund for order 123",
        raw_payload={"amount": 50, "currency": "EUR", "order_id": 123},
        auto_summarize=True,
        callback_url="http://localhost:9000/resume",
    )
"""

from typing import Any, Optional

import httpx


class HITLClientError(Exception):
    pass


class HITLClient:
    def __init__(self, base_url: str = "http://localhost:8000", api_key: Optional[str] = None):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self._client = httpx.Client(timeout=30)

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _raise_on_error(self, response: httpx.Response) -> None:
        if response.is_success:
            return
        try:
            detail = response.json().get("detail", response.text)
        except Exception:
            detail = response.text
        raise HITLClientError(f"HTTP {response.status_code}: {detail}")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def create_approval(
        self,
        title: str,
        raw_payload: dict[str, Any] | None = None,
        human_summary: Optional[str] = None,
        key_facts: Optional[list[str]] = None,
        recommended_action: str = "review",
        risk_level: str = "medium",
        source_system: str = "",
        external_workflow_id: str = "",
        callback_url: Optional[str] = None,
        callback_method: str = "POST",
        callback_headers: Optional[dict[str, str]] = None,
        preferred_channels: Optional[list[str]] = None,
        reviewer_hint: Optional[str] = None,
        expires_at: Optional[str] = None,
        auto_summarize: bool = False,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "title": title,
            "recommended_action": recommended_action,
            "risk_level": risk_level,
            "source_system": source_system,
            "external_workflow_id": external_workflow_id,
            "key_facts": key_facts or [],
            "raw_payload": raw_payload or {},
            "preferred_channels": preferred_channels or ["ui"],
            "reviewer_hint": reviewer_hint,
            "expires_at": expires_at,
            "auto_summarize": auto_summarize,
        }

        if human_summary is not None:
            body["human_summary"] = human_summary
        else:
            body["human_summary"] = ""

        if callback_url:
            body["callback"] = {
                "url": callback_url,
                "method": callback_method,
                "headers": callback_headers or {},
            }

        resp = self._client.post(self._url("/api/approvals"), json=body, headers=self._headers())
        self._raise_on_error(resp)
        return resp.json()

    def get_approval(self, approval_id: str) -> dict[str, Any]:
        resp = self._client.get(self._url(f"/api/approvals/{approval_id}"), headers=self._headers())
        self._raise_on_error(resp)
        return resp.json()

    def list_approvals(
        self,
        status: Optional[str] = None,
        source_system: Optional[str] = None,
        risk_level: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        params = {}
        if status:
            params["status"] = status
        if source_system:
            params["source_system"] = source_system
        if risk_level:
            params["risk_level"] = risk_level
        resp = self._client.get(self._url("/api/approvals"), params=params, headers=self._headers())
        self._raise_on_error(resp)
        return resp.json()

    def decide_approval(
        self,
        approval_id: str,
        decision: str,
        comment: Optional[str] = None,
        decided_by: str = "python-client",
    ) -> dict[str, Any]:
        body = {
            "decision": decision,
            "comment": comment,
            "decided_by": decided_by,
        }
        resp = self._client.post(
            self._url(f"/api/approvals/{approval_id}/decision"),
            json=body,
            headers=self._headers(),
        )
        self._raise_on_error(resp)
        return resp.json()

    def summarize_payload(
        self,
        raw_payload: dict[str, Any],
        context: Optional[str] = None,
        hints: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        body = {
            "raw_payload": raw_payload,
            "context": context,
            "hints": hints or [],
        }
        resp = self._client.post(self._url("/api/approvals/summarize"), json=body, headers=self._headers())
        self._raise_on_error(resp)
        return resp.json()

    def close(self) -> None:
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
