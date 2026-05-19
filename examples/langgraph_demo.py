"""
HITL Approval Layer — LangGraph-style AI Agent Demo

This script demonstrates the interrupt/resume pattern used by AI agent
frameworks (LangGraph, CrewAI, AutoGen, etc.) where an agent pauses at a
decision point, waits for human approval, then resumes with the decision.

No framework dependency required — this is pattern reference code.

Usage:
    python examples/langgraph_demo.py [--api-url http://localhost:8000]

Flow:
  1. Agent evaluates a situation (simulated)
  2. Agent creates an approval request and PAUSES
  3. Human reviews and decides (simulated here; in production, a real human
     approves via the web UI or Slack)
  4. Agent polls or receives callback with decision
  5. Agent resumes execution with the human decision

Use case: AI agent wants to send a refund but needs human sign-off.
"""

import argparse
import json
import sys
import time
import urllib.request
import urllib.error


# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------

def api_url(path, base):
    return f"{base.rstrip('/')}{path}"


def req(method, url, body=None):
    data = json.dumps(body).encode("utf-8") if body else None
    headers = {"Content-Type": "application/json"} if body else {}
    r = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(r, timeout=10) as resp:
        return json.loads(resp.read().decode())


# ---------------------------------------------------------------------------
# Simulated AI Agent
# ---------------------------------------------------------------------------

class RefundAgent:
    """
    Simulates an AI agent that:
      1. Evaluates a refund request
      2. Pauses for human approval
      3. Resumes with the decision
    """

    def __init__(self, name="langgraph-refund-agent", api_url="http://localhost:8000"):
        self.name = name
        self.api_url = api_url
        self.base = api_url

    def evaluate(self, customer_id: int, amount: float, reason: str) -> dict:
        """
        Agent evaluates the situation and produces a recommendation.
        In production, this would be an LLM call or rule engine.
        """
        print(f"\n{'='*60}")
        print(f"[{self.name}] EVALUATING")
        print(f"{'='*60}")
        print(f"  Customer: {customer_id}")
        print(f"  Amount:   ${amount}")
        print(f"  Reason:   {reason}")

        risk_score = 0.0
        recommended = "approve"

        if amount > 500:
            risk_score += 0.4
            print(f"  [risk] Amount > $500: +0.40")
        if "duplicate" in reason.lower():
            risk_score += 0.3
            print(f"  [risk] Keyword 'duplicate': +0.30")
        if amount > 100:
            risk_score += 0.2
            print(f"  [risk] Amount > $100: +0.20")

        if risk_score > 0.5:
            recommended = "review"
            print(f"  [decision] Risk score {risk_score:.2f} > 0.5: needs human review")
        else:
            print(f"  [decision] Risk score {risk_score:.2f}: auto-approve ok, but requesting review per policy")

        risk_level = "low"
        if risk_score > 0.7:
            risk_level = "high"
        elif risk_score > 0.4:
            risk_level = "medium"

        return {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "recommended_action": recommended,
        }

    def create_interrupt(self, evaluation: dict, customer_id: int, amount: float, reason: str) -> str:
        """
        Create an approval request (the interrupt point).
        Returns the approval ID to poll against.
        """
        print(f"\n{'='*60}")
        print(f"[{self.name}] PAUSING — requesting human approval")
        print(f"{'='*60}")

        body = {
            "title": f"Approve refund for customer {customer_id}",
            "human_summary": (
                f"Customer {customer_id} is requesting a ${amount} refund. "
                f"Reason: {reason}. "
                f"AI recommendation: {evaluation['recommended_action']}. "
                f"Risk score: {evaluation['risk_score']:.2f}."
            ),
            "recommended_action": evaluation["recommended_action"],
            "risk_level": evaluation["risk_level"],
            "source_system": self.name,
            "external_workflow_id": f"refund-{customer_id}",
            "key_facts": [
                f"Customer ID: {customer_id}",
                f"Refund amount: ${amount}",
                f"Reason: {reason}",
                f"AI risk score: {evaluation['risk_score']:.2f}",
                f"Recommendation: {evaluation['recommended_action']}",
            ],
            "raw_payload": {
                "customer_id": customer_id,
                "amount": amount,
                "reason": reason,
                "risk_score": evaluation["risk_score"],
                "agent": self.name,
            },
            "callback": {
                "url": f"{self.api_url}/api/approvals",
                "method": "POST",
            },
            "preferred_channels": ["ui", "slack"],
        }

        result = req("POST", api_url("/api/approvals", self.base), body=body)
        approval_id = result["id"]
        print(f"  Interrupt created: {approval_id[:8]}...")
        print(f"  Status: {result['status']}")
        print(f"  Risk: {result['risk_level']}")

        detail = req("GET", api_url(f"/api/approvals/{approval_id}", self.base))
        print(f"  Audit events: {len(detail['audit_events'])}")
        for evt in detail["audit_events"]:
            print(f"    [{evt['event_type']}] {evt['detail']}")

        return approval_id

    def wait_for_decision(self, approval_id: str, poll_interval: float = 1.0, max_wait: float = 60.0) -> dict:
        """
        Poll for the human decision.
        In production, you would use a callback URL instead of polling.
        This simulates both patterns.
        """
        print(f"\n{'='*60}")
        print(f"[{self.name}] WAITING for human decision")
        print(f"{'='*60}")

        elapsed = 0.0
        while elapsed < max_wait:
            detail = req("GET", api_url(f"/api/approvals/{approval_id}", self.base))
            status = detail["status"]

            if status != "pending":
                print(f"\n  Decision received after {elapsed:.1f}s!")
                print(f"  Status: {status}")
                print(f"  Decided by: {detail.get('decided_by', 'unknown')}")
                print(f"  Comment: {detail.get('decision_comment', 'none')}")
                print(f"  Decided at: {detail.get('decided_at')}")

                print(f"\n  Final audit trail:")
                for evt in detail["audit_events"]:
                    print(f"    [{evt['event_type']}] {evt.get('actor', '')} | {evt['detail'][:70]}")
                return detail

            dots = "." * (int(elapsed) % 4 + 1)
            print(f"\r  Polling{dots.ljust(4)} ({elapsed:.0f}s elapsed)", end="")
            time.sleep(poll_interval)
            elapsed += poll_interval

        raise TimeoutError(f"No decision after {max_wait}s")

    def resume(self, decision: dict):
        """
        Agent resumes execution based on the human decision.
        """
        print(f"\n{'='*60}")
        print(f"[{self.name}] RESUMING")
        print(f"{'='*60}")

        status = decision["status"]

        if status == "approved":
            print(f"  Decision: APPROVED")
            self._execute_refund(decision)
        elif status == "rejected":
            print(f"  Decision: REJECTED")
            self._handle_rejection(decision)
        else:
            print(f"  Decision: {status} (unexpected)")

    def _execute_refund(self, decision: dict):
        print(f"\n  Processing refund...")
        print(f"  Calling payment API to issue refund")
        print(f"  Sending confirmation email to customer")
        print(f"  Logging decision to audit system")
        print(f"  Refund complete!")

    def _handle_rejection(self, decision: dict):
        comment = decision.get("decision_comment", "")
        print(f"\n  Refund denied.")
        print(f"  Reviewer comment: {comment}")
        print(f"  Notifying customer of rejection")
        print(f"  Logging rejection in audit system")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def simulate_human_decision(api_url: str, approval_id: str, decision: str):
    """Simulate a human reviewer making a decision (via web UI or Slack)."""
    print(f"\n{'='*60}")
    print(f"[HUMAN REVIEWER] Making decision...")
    print(f"{'='*60}")

    result = req(
        "POST",
        api_url(f"/api/approvals/{approval_id}/decision", api_url),
        body={
            "decision": decision,
            "comment": "Refund is valid. Customer was double-charged per billing records.",
            "decided_by": "support-manager",
        },
    )
    print(f"  Decision recorded: {result['status']}")
    return result


def main():
    parser = argparse.ArgumentParser(
        description="HITL Approval Layer — LangGraph-style AI Agent Demo"
    )
    parser.add_argument(
        "--api-url", default="http://localhost:8000", help="Backend API URL"
    )
    args = parser.parse_args()
    base = args.api_url

    print("\n" + "=" * 60)
    print("HITL APPROVAL LAYER — AI AGENT INTERRUPT DEMO")
    print("=" * 60)
    print(f"  Pattern: agent pauses → human reviews → agent resumes")
    print(f"  Backend: {base}")
    print(f"  UI:      http://localhost:3000")

    health = req("GET", api_url("/health", base))
    if health.get("status") != "ok":
        raise SystemExit(f"Backend not healthy at {base}/health")
    print(f"  Health:  {health['status']}\n")

    # Initialize agent
    agent = RefundAgent(api_url=base)

    # Step 1: Agent evaluates
    evaluation = agent.evaluate(
        customer_id=2041,
        amount=120.0,
        reason="Duplicate billing charge — customer was charged twice",
    )

    # Step 2: Agent creates interrupt
    approval_id = agent.create_interrupt(
        evaluation=evaluation,
        customer_id=2041,
        amount=120.0,
        reason="Duplicate billing charge",
    )

    # Step 3: Human decides (in reality, they'd use the web UI)
    # Wait a moment so the demo shows polling in action
    print("\n  (Simulating a human reviewing in the web UI...)")
    time.sleep(0.5)
    simulate_human_decision(base, approval_id, "approved")

    # Step 4: Agent waits (would poll or receive callback)
    decision = agent.wait_for_decision(approval_id, poll_interval=0.5, max_wait=5)

    # Step 5: Agent resumes
    agent.resume(decision)

    print(f"\n{'='*60}")
    print("DEMO COMPLETE")
    print(f"{'='*60}")
    print(f"  This pattern works with:")
    print(f"    - LangGraph (node → interrupt → resume)")
    print(f"    - CrewAI (task → human_input → next task)")
    print(f"    - AutoGen (agent → user_proxy → resume)")
    print(f"    - Custom workflows (POST approval → poll/callback → continue)")
    print()


if __name__ == "__main__":
    main()
