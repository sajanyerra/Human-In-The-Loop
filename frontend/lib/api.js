const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function fetchApprovals(status) {
  const url = status
    ? `${API_URL}/api/approvals?status=${status}`
    : `${API_URL}/api/approvals`;
  const res = await fetch(url, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to fetch approvals");
  return res.json();
}

export async function fetchApproval(id) {
  const res = await fetch(`${API_URL}/api/approvals/${id}`, { cache: "no-store" });
  if (!res.ok) throw new Error("Approval not found");
  return res.json();
}

export async function submitDecision(id, action, comment) {
  const res = await fetch(`${API_URL}/api/approvals/${id}/decide`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action, comment: comment || null, decided_by: "local-admin" }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Decision failed");
  }
  return res.json();
}
