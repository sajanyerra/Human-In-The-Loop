import json
import os

import httpx

from app.notifications.base import AbstractChannelProvider


class SlackProvider(AbstractChannelProvider):
    def send(self, approval: dict | None, message: str, base_url: str = "http://localhost:3000") -> bool:
        webhook_url = os.environ.get("HITL_SLACK_WEBHOOK_URL")
        if not webhook_url:
            raise ValueError("HITL_SLACK_WEBHOOK_URL is not configured")

        if approval is not None:
            blocks = self._build_approval_card(approval, base_url)
        else:
            blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": message}}]

        body = {"blocks": blocks}
        with httpx.Client(timeout=10) as client:
            resp = client.post(webhook_url, json=body)
            return resp.is_success

    def _build_approval_card(self, approval: dict, base_url: str) -> list[dict]:
        approval_id = approval["id"]
        detail_url = f"{base_url.rstrip('/')}/approvals/{approval_id}"

        risk_emoji = {"low": "🟢", "medium": "🟡", "high": "🔴"}.get(approval.get("risk_level", ""), "⚪")

        blocks = [
            {
                "type": "header",
                "text": {"type": "plain_text", "text": f"New Approval: {approval['title']}", "emoji": True},
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"{approval['human_summary']}",
                },
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Risk:* {risk_emoji} {approval.get('risk_level', 'N/A')}"},
                    {"type": "mrkdwn", "text": f"*Recommendation:* {approval.get('recommended_action', 'N/A')}"},
                    {"type": "mrkdwn", "text": f"*Source:* {approval.get('source_system', 'N/A')}"},
                    {"type": "mrkdwn", "text": f"*Status:* {approval.get('status', 'pending')}"},
                ],
            },
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "Review in HITL", "emoji": True},
                        "url": detail_url,
                        "action_id": "review_approval",
                    }
                ],
            },
        ]

        if approval.get("key_facts"):
            try:
                facts = json.loads(approval["key_facts"]) if isinstance(approval["key_facts"], str) else approval["key_facts"]
            except (json.JSONDecodeError, TypeError):
                facts = []
            if facts:
                facts_text = "\n".join([f"• {f}" for f in facts[:5]])
                blocks.insert(3, {
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": f"*Key Facts:*\n{facts_text}"},
                })

        return blocks
