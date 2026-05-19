"""
HITL Approval Layer — Generic Workflow Demo Client

Zero-dependency Python script that walks through the full v2 approval workflow.
Use this as a reference for integrating HITL into any automation pipeline.

Usage:
    python examples/generic_workflow_client.py [--api-url http://localhost:8000]

The script simulates two real-world workflows:
  1. A CI/CD deploy pipeline requesting approval before production release.
  2. A security agent requesting approval before deleting a flagged account.
"""

import argparse
import json
import sys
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
    try:
        with urllib.request.urlopen(r, timeout=10) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        detail = e.read().decode()
        try:
            detail = json.loads(detail).get("detail", detail)
        except (json.JSONDecodeError, TypeError):
            pass
        return {"error": True, "status": e.code, "detail": detail}


# ---------------------------------------------------------------------------
# Scenario 1: CI/CD deployment gate
# ---------------------------------------------------------------------------

def deploy_scenario(base_url):
    print("=" * 60)
    print("SCENARIO 1: CI/CD Deploy Pipeline")
    print("=" * 60)

    print("\n--- Step 1: Build passes, pipeline pauses for approval ---\n")
    body = {
        "title": "Deploy payment-service v2.3 to production",
        "human_summary": (
            "This release includes the new fraud-detection module and a fix for "
            "duplicate payment processing. All staging tests passed. Rollback "
            "plan is ready if needed."
        ),
        "recommended_action": "approve",
        "risk_level": "low",
        "source_system": "ci-cd-pipeline",
        "external_workflow_id": "deploy-8821",
        "key_facts": [
            "147 unit tests pass, 23 integration tests pass",
            "Staging smoke test verified by QA team",
            "Rollback script tested and ready",
            "No database migration required",
        ],
        "raw_payload": {
            "service": "payment-service",
            "version": "2.3",
            "commit": "a1b2c3d",
            "branch": "main",
        },
        "callback": {
            "url": f"{base_url}/api/approvals",
            "method": "POST",
            "headers": {"Authorization": "Bearer demo-token"},
        },
        "preferred_channels": ["ui", "slack"],
    }
    result = req("POST", api_url("/api/approvals", base_url), body=body)
    approval_id = result["id"]
    print(f"  Approval created: {approval_id[:8]}...")
    print(f"  Status: {result['status']}")
    print(f"  Workflow ID: {result['external_workflow_id']}")
    print(f"  Pipeline is now paused, waiting for human review...")

    print("\n--- Step 2: Reviewer checks the inbox ---\n")
    detail = req("GET", api_url(f"/api/approvals/{approval_id}", base_url))
    print(f"  Title: {detail['title']}")
    print(f"  Summary: {detail['human_summary'][:80]}...")
    print(f"  Risk: {detail['risk_level']}")
    print(f"  Recommendation: {detail['recommended_action']}")
    print(f"  Key facts:")
    facts = json.loads(detail["key_facts"])
    for f in facts:
        print(f"    - {f}")
    print(f"  Audit events: {len(detail['audit_events'])}")

    print("\n--- Step 3: Reviewer approves ---\n")
    decision = req(
        "POST",
        api_url(f"/api/approvals/{approval_id}/decision", base_url),
        body={
            "decision": "approved",
            "comment": "Changes verified in staging. Proceed with deployment.",
            "decided_by": "ops-manager",
        },
    )
    print(f"  Decision: {decision['status']}")
    print(f"  Decided by: {decision['decided_by']}")
    print(f"  Decided at: {decision['decided_at']}")

    print("\n--- Step 4: Pipeline resumes via callback ---\n")
    print(f"  Callback sent to: {detail['callback_url']}")
    print(f"  Pipeline can now read decision and continue deployment.")
    print(f"  Deployment proceeds: docker push, kubectl apply, etc.")

    # Idempotency check
    print("\n--- Step 5: Idempotency guard ---\n")
    double = req(
        "POST",
        api_url(f"/api/approvals/{approval_id}/decision", base_url),
        body={"decision": "rejected", "decided_by": "evil-bot"},
    )
    if double.get("error"):
        print(f"  Blocked (HTTP {double['status']}): {double['detail']}")
    else:
        print("  FAIL: should have been blocked")

    print("\n--- Step 6: Final audit trail ---\n")
    final = req("GET", api_url(f"/api/approvals/{approval_id}", base_url))
    print(f"  Total events: {len(final['audit_events'])}")
    for evt in final["audit_events"]:
        print(f"    [{evt['event_type']}] {evt.get('actor', '')} | {evt['detail'][:70]}")


# ---------------------------------------------------------------------------
# Scenario 2: Security agent requesting account deletion
# ---------------------------------------------------------------------------

def security_scenario(base_url):
    print("\n\n" + "=" * 60)
    print("SCENARIO 2: Security Agent — Account Deletion")
    print("=" * 60)

    print("\n--- Step 1: Security agent detects suspicious activity ---\n")
    body = {
        "title": "Delete user account #4521 — suspicious activity",
        "human_summary": (
            "Account #4521 triggered 12 failed-login events from 4 different "
            "countries within 10 minutes. Account is 3 days old. AI security "
            "agent recommends immediate deletion."
        ),
        "recommended_action": "reject",
        "risk_level": "high",
        "source_system": "security-agent",
        "external_workflow_id": "delete-4521",
        "key_facts": [
            "12 failed logins in 10 minutes",
            "IPs from US, RU, CN, BR",
            "Account created 3 days ago",
            "No verified email or phone",
            "Flagged as 'credential-stuffing' by pattern engine",
        ],
        "raw_payload": {
            "user_id": 4521,
            "flags": ["credential_stuffing", "new_account"],
            "ip_addresses": ["1.2.3.4", "5.6.7.8", "9.10.11.12", "13.14.15.16"],
            "risk_score": 0.94,
        },
        "callback": {
            "url": f"{base_url}/api/approvals",
            "method": "POST",
        },
        "preferred_channels": ["ui", "teams", "email"],
        "reviewer_hint": "security-lead",
    }
    result = req("POST", api_url("/api/approvals", base_url), body=body)
    approval_id = result["id"]
    print(f"  Approval created: {approval_id[:8]}...")
    print(f"  Status: {result['status']}")
    print(f"  Risk: {result['risk_level']}")
    print(f"  Channels: {result['preferred_channels']}")
    print(f"  System pauses, waiting for human review...")

    print("\n--- Step 2: Reviewer inspects and rejects ---\n")
    decision = req(
        "POST",
        api_url(f"/api/approvals/{approval_id}/decision", base_url),
        body={
            "decision": "rejected",
            "comment": (
                "Insufficient evidence for permanent deletion. "
                "Apply temporary account freeze and notify user instead."
            ),
            "decided_by": "security-lead",
        },
    )
    print(f"  Decision: {decision['status']}")
    print(f"  Decided by: {decision['decided_by']}")
    print(f"  Comment: {decision['decision_comment'][:70]}...")

    print("\n--- Step 3: Workflow applies reviewer guidance ---\n")
    print(f"  Security agent receives callback: decision={decision['status']}")
    print(f"  Agent applies account freeze instead of deletion.")
    print(f"  Agent sends notification email to user.")

    final = req("GET", api_url(f"/api/approvals/{approval_id}", base_url))
    print(f"\n  Audit events: {len(final['audit_events'])}")
    for evt in final["audit_events"]:
        print(f"    [{evt['event_type']}] {evt.get('actor', '')} | {evt['detail'][:70]}")


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------

def summary(base_url):
    print("\n\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    all_list = req("GET", api_url("/api/approvals", base_url))
    approved = req("GET", api_url("/api/approvals?status=approved", base_url))
    rejected = req("GET", api_url("/api/approvals?status=rejected", base_url))
    pending = req("GET", api_url("/api/approvals?status=pending", base_url))

    print(f"\n  Total requests: {len(all_list)}")
    print(f"  Approved:       {len(approved)}")
    print(f"  Rejected:       {len(rejected)}")
    print(f"  Pending:        {len(pending)}")

    channels = req("GET", api_url("/api/channels", base_url))
    print(f"\n  Channel status:")
    for p in channels.get("providers", []):
        print(f"    {p['provider']:8s}  enabled={p['enabled']!s:5s}  configured={p['configured']!s:5s}")

    print(f"\n  Open http://localhost:3000 to review in the web UI.")
    print(f"  API docs: http://localhost:8000/docs\n")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="HITL Approval Layer — Generic Workflow Demo"
    )
    parser.add_argument(
        "--api-url", default="http://localhost:8000", help="Backend API URL"
    )
    args = parser.parse_args()
    base = args.api_url

    print("\n" + "=" * 60)
    print("HITL APPROVAL LAYER — WORKFLOW DEMO")
    print("=" * 60)
    print(f"  Backend: {base}")
    print(f"  UI:      http://localhost:3000")

    # Health check
    health = req("GET", api_url("/health", base))
    if health.get("status") != "ok":
        raise SystemExit(f"Backend not healthy at {base}/health")
    print(f"  Health:  {health['status']}\n")

    deploy_scenario(base)
    security_scenario(base)
    summary(base)


if __name__ == "__main__":
    main()
