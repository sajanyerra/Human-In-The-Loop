import json
import os

import httpx

from app.notifications.base import AbstractChannelProvider


class TeamsProvider(AbstractChannelProvider):
    def send(self, approval: dict | None, message: str, base_url: str = "http://localhost:3000") -> bool:
        webhook_url = os.environ.get("HITL_TEAMS_WEBHOOK_URL")
        if not webhook_url:
            raise ValueError("HITL_TEAMS_WEBHOOK_URL is not configured")

        if approval is not None:
            payload = self._build_approval_card(approval, base_url)
        else:
            payload = {"text": message}

        with httpx.Client(timeout=10) as client:
            resp = client.post(webhook_url, json=payload)
            return resp.is_success

    def _build_approval_card(self, approval: dict, base_url: str) -> dict:
        approval_id = approval["id"]
        detail_url = f"{base_url.rstrip('/')}/approvals/{approval_id}"

        facts = []
        try:
            raw = approval.get("key_facts", "[]")
            facts = json.loads(raw) if isinstance(raw, str) else raw
        except (json.JSONDecodeError, TypeError):
            pass

        facts_md = "\n\n".join([f"- {f}" for f in facts[:5]]) if facts else ""

        text = (
            f"**{approval['title']}**\n\n"
            f"{approval['human_summary']}\n\n"
            f"**Risk:** {approval.get('risk_level', 'N/A')} | "
            f"**Recommendation:** {approval.get('recommended_action', 'N/A')} | "
            f"**Source:** {approval.get('source_system', 'N/A')}\n\n"
            f"{facts_md}\n\n"
            f"[Review in HITL]({detail_url})"
        )

        return {
            "@type": "MessageCard",
            "@context": "http://schema.org/extensions",
            "themeColor": "0076D7",
            "summary": f"New Approval: {approval['title']}",
            "title": approval["title"],
            "text": text,
            "potentialAction": [
                {
                    "@type": "OpenUri",
                    "name": "Review in HITL",
                    "targets": [{"os": "default", "uri": detail_url}],
                }
            ],
        }
