"""
HITL Approval Demo Client

A lightweight Python script that walks through the full approval workflow
— create a request, poll for status, approve/reject, and inspect the audit trail.

Usage:
    python examples/client.py [--api-url http://localhost:8000]
"""

import argparse
import json
import sys
import time
import urllib.request
import urllib.error


def api_url(path, base):
    return f"{base.rstrip('/')}{path}"


def request(method, url, body=None):
    data = json.dumps(body).encode("utf-8") if body else None
    headers = {"Content-Type": "application/json"} if body else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        detail = e.read().decode()
        try:
            detail = json.loads(detail).get("detail", detail)
        except (json.JSONDecodeError, TypeError):
            pass
        raise SystemExit(f"HTTP {e.code}: {detail}")


def main():
    parser = argparse.ArgumentParser(description="HITL Approval Demo Client")
    parser.add_argument("--api-url", default="http://localhost:8000", help="Backend API URL")
    args = parser.parse_args()

    base = args.api_url

    # Health check
    print("=== 1. Health check ===")
    health = request("GET", api_url("/health", base))
    print(f"  status: {health['status']}")

    # Create an approval request
    print()
    print("=== 2. Create approval request ===")
    create_body = {
        "title": "Deploy payment-service v2.3 to production",
        "summary": "Release new payment module with fraud-detection improvements.",
        "payload": json.dumps({
            "external_workflow_id": "deploy-8821",
            "version": "2.3",
            "risk": "low",
        }),
        "callback_url": f"{base}/api/approvals",  # can be any URL; demo points back
    }
    approval = request("POST", api_url("/api/approvals", base), body=create_body)
    approval_id = approval["id"]
    print(f"  id:      {approval_id}")
    print(f"  status:  {approval['status']}")
    print(f"  title:   {approval['title']}")

    # List pending approvals
    print()
    print("=== 3. List pending approvals ===")
    pending = request("GET", api_url("/api/approvals?status=pending", base))
    print(f"  count:   {len(pending)} pending")
    for a in pending:
        print(f"    - {a['title']} ({a['id']})")

    # Fetch detail with audit trail
    print()
    print("=== 4. Approval detail + audit trail ===")
    detail = request("GET", api_url(f"/api/approvals/{approval_id}", base))
    print(f"  summary:  {detail['summary']}")
    print(f"  audit events: {len(detail['audit_events'])}")
    for evt in detail["audit_events"]:
        print(f"    [{evt['action']}] {evt['detail']}")

    # Approve it
    print()
    print("=== 5. Approve the request ===")
    decision = request(
        "POST",
        api_url(f"/api/approvals/{approval_id}/decide", base),
        body={
            "action": "approve",
            "comment": "Changes look good, fraud-detection tests pass.",
            "decided_by": "demo-user",
        },
    )
    print(f"  status:      {decision['status']}")
    print(f"  decided_by:  {decision['decided_by']}")
    print(f"  decided_at:  {decision['decided_at']}")

    # Verify idempotency — trying again should fail
    print()
    print("=== 6. Double-decide (should fail) ===")
    try:
        request(
            "POST",
            api_url(f"/api/approvals/{approval_id}/decide", base),
            body={"action": "reject", "decided_by": "demo-user"},
        )
    except SystemExit as e:
        print(f"  blocked:  {e}")

    # Final audit trail
    print()
    print("=== 7. Final audit trail ===")
    detail2 = request("GET", api_url(f"/api/approvals/{approval_id}", base))
    print(f"  total audit events: {len(detail2['audit_events'])}")
    for evt in detail2["audit_events"]:
        print(f"    [{evt['action']}] {evt['detail']}")

    # Create a rejection example
    print()
    print("=== 8. Create and reject another request ===")
    reject_body = {
        "title": "Delete user account #4521",
        "summary": "Account flagged for suspicious activity — needs review.",
        "payload": json.dumps({"external_workflow_id": "delete-4521"}),
        "callback_url": None,
    }
    r2 = request("POST", api_url("/api/approvals", base), body=reject_body)
    r2_decision = request(
        "POST",
        api_url(f"/api/approvals/{r2['id']}/decide", base),
        body={
            "action": "reject",
            "comment": "Not enough evidence to justify account deletion.",
            "decided_by": "demo-user",
        },
    )
    print(f"  id:          {r2['id']}")
    print(f"  status:      {r2_decision['status']}")
    print(f"  decided_by:  {r2_decision['decided_by']}")
    print(f"  decided_at:  {r2_decision['decided_at']}")

    # Show counts
    print()
    print("=== 9. Summary counts ===")
    approved = request("GET", api_url("/api/approvals?status=approved", base))
    rejected = request("GET", api_url("/api/approvals?status=rejected", base))
    pending2 = request("GET", api_url("/api/approvals?status=pending", base))
    print(f"  approved:  {len(approved)}")
    print(f"  rejected:  {len(rejected)}")
    print(f"  pending:   {len(pending2)}")

    print()
    print("Demo complete! Visit http://localhost:3000 to see the inbox.")


if __name__ == "__main__":
    main()
