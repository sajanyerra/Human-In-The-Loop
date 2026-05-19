const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function fetchApprovals(params = {}) {
  const sp = new URLSearchParams();
  if (params.status) sp.set("status", params.status);
  if (params.source_system) sp.set("source_system", params.source_system);
  if (params.risk_level) sp.set("risk_level", params.risk_level);
  const qs = sp.toString();
  const url = `${API_URL}/api/approvals${qs ? "?" + qs : ""}`;
  const res = await fetch(url, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to fetch approvals");
  return res.json();
}

export async function fetchApproval(id) {
  const res = await fetch(`${API_URL}/api/approvals/${id}`, { cache: "no-store" });
  if (!res.ok) throw new Error("Approval not found");
  return res.json();
}

export async function submitDecision(id, decision, comment) {
  const res = await fetch(`${API_URL}/api/approvals/${id}/decision`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      decision,
      comment: comment || null,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Decision failed");
  }
  return res.json();
}

export async function fetchChannels() {
  const res = await fetch(`${API_URL}/api/channels`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to fetch channels");
  return res.json();
}

export async function testChannel(provider, message) {
  const res = await fetch(`${API_URL}/api/channels/test`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ provider, message }),
  });
  return res.json();
}

export async function createApproval(body) {
  const res = await fetch(`${API_URL}/api/approvals`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to create approval");
  }
  return res.json();
}
