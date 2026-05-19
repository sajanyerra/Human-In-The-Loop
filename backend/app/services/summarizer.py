import json
import os
from typing import Any, Optional

import httpx


class SummarizationResult:
    human_summary: str
    key_facts: list[str]
    recommended_action: str
    risk_level: str

    def __init__(self, human_summary: str, key_facts: list[str], recommended_action: str, risk_level: str):
        self.human_summary = human_summary
        self.key_facts = key_facts
        self.recommended_action = recommended_action
        self.risk_level = risk_level

    def to_dict(self) -> dict[str, Any]:
        return {
            "human_summary": self.human_summary,
            "key_facts": self.key_facts,
            "recommended_action": self.recommended_action,
            "risk_level": self.risk_level,
        }


class SummarizerNotConfigured(Exception):
    pass


def summarize_payload(
    raw_payload: dict[str, Any],
    context: str | None = None,
    hints: list[str] | None = None,
) -> SummarizationResult:
    endpoint = os.environ.get("HITL_SUMMARIZER_ENDPOINT")
    if not endpoint:
        raise SummarizerNotConfigured(
            "HITL_SUMMARIZER_ENDPOINT is not set. "
            "Set it to an LLM summarization endpoint, or provide human_summary/key_facts manually."
        )

    body = {
        "raw_payload": raw_payload,
        "context": context or "",
        "hints": hints or [],
    }

    api_key = os.environ.get("HITL_SUMMARIZER_API_KEY")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    with httpx.Client(timeout=30) as client:
        resp = client.post(endpoint, json=body, headers=headers)
        resp.raise_for_status()
        data = resp.json()

    return SummarizationResult(
        human_summary=data.get("human_summary", ""),
        key_facts=data.get("key_facts", []),
        recommended_action=data.get("recommended_action", "review"),
        risk_level=data.get("risk_level", "medium"),
    )
