"use client";

import { useState } from "react";
import StatusBadge from "./StatusBadge";

export default function DecisionPanel({ onSubmit, alreadyDecided, decisionResult }) {
  const [comment, setComment] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const handle = async (decision) => {
    setError(null);
    setSubmitting(true);
    try {
      await onSubmit(decision, comment);
      setComment("");
    } catch (e) {
      setError(e.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="decision-panel">
      <h3>Your Decision</h3>
      {error && <div className="banner banner-error" style={{ marginBottom: 12 }}>{error}</div>}
      {alreadyDecided ? (
        <div className="decision-panel-decided">
          <p>Decision recorded</p>
          {decisionResult && <div className="decided-badge-wrap" style={{ marginTop: 8 }}><StatusBadge status={decisionResult} /></div>}
        </div>
      ) : (
        <>
          <textarea
            className="comment-area"
            placeholder="Add a comment (optional)..."
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            disabled={submitting}
          />
          <div className="decision-btn-row">
            <button className="btn btn-approve" disabled={submitting} onClick={() => handle("approved")}>
              {submitting ? (
                <span className="btn-loading">
                  <span className="btn-spinner" />
                  Approving...
                </span>
              ) : (
                "Approve"
              )}
            </button>
            <button className="btn btn-reject" disabled={submitting} onClick={() => handle("rejected")}>
              {submitting ? (
                <span className="btn-loading">
                  <span className="btn-spinner" />
                  Rejecting...
                </span>
              ) : (
                "Reject"
              )}
            </button>
          </div>
        </>
      )}
    </div>
  );
}
