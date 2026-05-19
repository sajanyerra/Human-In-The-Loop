"use client";

import { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { fetchApproval, submitDecision } from "../../lib/api";
import StatusBadge from "../components/StatusBadge";
import JsonBlock from "../components/JsonBlock";

export default function ApprovalDetailPage() {
  const params = useParams();
  const router = useRouter();
  const [approval, setApproval] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [comment, setComment] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    fetchApproval(params.id)
      .then((data) => {
        setApproval(data);
        setError(null);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [params.id]);

  const handleDecide = async (action) => {
    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      await submitDecision(params.id, action, comment);
      const refreshed = await fetchApproval(params.id);
      setApproval(refreshed);
      setSuccess(`Request ${action}d successfully.`);
    } catch (e) {
      setError(e.message);
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="container">
        <div className="empty-state"><p>Loading...</p></div>
      </div>
    );
  }

  if (error && !approval) {
    return (
      <div className="container">
        <div className="error-banner">{error}</div>
        <button className="btn btn-back" onClick={() => router.push("/")}>
          &larr; Back to Inbox
        </button>
      </div>
    );
  }

  if (!approval) return null;

  const isPending = approval.status === "pending";

  return (
    <div className="container">
      <button className="btn btn-back" onClick={() => router.push("/")} style={{ marginBottom: 20 }}>
        &larr; Back to Inbox
      </button>

      {error && <div className="error-banner">{error}</div>}
      {success && <div className="success-banner">{success}</div>}

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 4 }}>
        <h1 className="page-title">{approval.title}</h1>
        <StatusBadge status={approval.status} />
      </div>
      <p className="page-subtitle" style={{ fontSize: "1rem", color: "#4b5563" }}>
        {approval.summary}
      </p>

      <div className="detail-grid">
        <div className="detail-field">
          <div className="detail-field-label">Status</div>
          <div className="detail-field-value">
            <StatusBadge status={approval.status} />
          </div>
        </div>
        <div className="detail-field">
          <div className="detail-field-label">Created</div>
          <div className="detail-field-value">
            {new Date(approval.created_at + "Z").toLocaleString()}
          </div>
        </div>
        {approval.decided_at && (
          <div className="detail-field">
            <div className="detail-field-label">Decided</div>
            <div className="detail-field-value">
              {new Date(approval.decided_at + "Z").toLocaleString()}
            </div>
          </div>
        )}
        {approval.decided_by && (
          <div className="detail-field">
            <div className="detail-field-label">Decided By</div>
            <div className="detail-field-value">{approval.decided_by}</div>
          </div>
        )}
        {approval.callback_url && (
          <div className="detail-field">
            <div className="detail-field-label">Callback URL</div>
            <div className="detail-field-value" style={{ fontSize: "0.85rem" }}>
              {approval.callback_url}
            </div>
          </div>
        )}
      </div>

      {isPending && (
        <>
          <textarea
            className="comment-input"
            placeholder="Add a comment (optional)..."
            value={comment}
            onChange={(e) => setComment(e.target.value)}
          />
          <div className="decision-bar">
            <button
              className="btn btn-approve"
              disabled={submitting}
              onClick={() => handleDecide("approve")}
            >
              {submitting ? "..." : "Approve"}
            </button>
            <button
              className="btn btn-reject"
              disabled={submitting}
              onClick={() => handleDecide("reject")}
            >
              {submitting ? "..." : "Reject"}
            </button>
          </div>
        </>
      )}

      <JsonBlock data={approval.payload} />

      {approval.audit_events && approval.audit_events.length > 0 && (
        <div className="audit-section">
          <h3>Audit Trail</h3>
          {approval.audit_events.map((evt) => (
            <div className="audit-item" key={evt.id}>
              <span className="audit-action">{evt.action}</span>
              <span className="audit-detail">{evt.detail}</span>
              <span className="audit-time">
                {new Date(evt.created_at + "Z").toLocaleString()}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
