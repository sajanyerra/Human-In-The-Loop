"use client";

import { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { fetchApproval, submitDecision } from "../../../lib/api";
import StatusBadge from "../../components/StatusBadge";
import RiskBadge from "../../components/RiskBadge";
import DecisionPanel from "../../components/DecisionPanel";
import AuditCard from "../../components/AuditCard";
import MetadataCard from "../../components/MetadataCard";
import JsonBlock from "../../components/JsonBlock";
import KeyFacts from "../../components/KeyFacts";
import ChannelBadge from "../../components/ChannelBadge";

function parseChannels(raw) {
  try { return JSON.parse(raw); } catch { return ["ui"]; }
}

function fmtTime(iso) {
  try { return new Date(iso + "Z").toLocaleString(); } catch { return iso; }
}

export default function ApprovalDetailPage() {
  const params = useParams();
  const router = useRouter();
  const [approval, setApproval] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [notFound, setNotFound] = useState(false);

  useEffect(() => { load(); }, [params.id]);

  const load = async () => {
    setLoading(true);
    setError(null);
    setNotFound(false);
    try {
      const data = await fetchApproval(params.id);
      setApproval(data);
    } catch (e) {
      if (e.message.includes("404") || e.message.includes("not found")) {
        setNotFound(true);
      }
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleDecide = async (decision, comment) => {
    setError(null);
    setSuccess(null);
    try {
      await submitDecision(params.id, decision, comment);
      const decisionWord = decision === "approved" ? "approved" : "rejected";
      setSuccess(`Request ${decisionWord}`);
      await load();
    } catch (e) {
      setError(e.message);
    }
  };

  if (loading) {
    return (
      <div>
        <button className="btn btn-back" onClick={() => router.push("/approvals")}>&larr; Inbox</button>
        <div className="loading-detail">
          <div className="loading-spinner">
            <div className="spinner-dot" />
            <div className="spinner-dot" />
            <div className="spinner-dot" />
          </div>
          <p className="loading-text">Loading approval...</p>
        </div>
      </div>
    );
  }

  if (notFound || (error && !approval)) {
    return (
      <div>
        <button className="btn btn-back" onClick={() => router.push("/approvals")}>&larr; Inbox</button>
        <div className="empty-state" style={{ padding: "100px 20px" }}>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <circle cx="12" cy="12" r="9" />
            <path d="M12 8v4M12 16h.01" strokeLinecap="round" />
          </svg>
          <h3>{notFound ? "Approval not found" : "Failed to load"}</h3>
          <p>{notFound ? "This approval may have been deleted or the URL is incorrect." : error}</p>
          <button className="btn btn-back" onClick={load} style={{ marginTop: 16 }}>Try again</button>
        </div>
      </div>
    );
  }

  if (!approval) return null;

  const isPending = approval.status === "pending";
  const channels = parseChannels(approval.preferred_channels);

  const callbackStatus = (() => {
    if (!approval.audit_events) return null;
    const callbackEvents = approval.audit_events.filter(
      (e) => e.event_type === "callback_success" || e.event_type === "callback_failure"
    );
    if (callbackEvents.length === 0) return null;
    const latest = callbackEvents[callbackEvents.length - 1];
    return {
      success: latest.event_type === "callback_success",
      time: latest.created_at,
      detail: latest.detail,
    };
  })();

  const parsedPayload = (() => {
    try {
      return typeof approval.payload === "string" ? JSON.parse(approval.payload) : approval.payload;
    } catch {
      return null;
    }
  })();

  const keyFactsFromPayload = (() => {
    if (!parsedPayload) return [];
    const interestingKeys = ["external_workflow_id", "amount", "user_id", "risk", "risk_score", "service", "version", "commit"];
    const facts = [];
    for (const key of interestingKeys) {
      if (parsedPayload[key] !== undefined) {
        facts.push(`${key}: ${parsedPayload[key]}`);
      }
    }
    return facts;
  })();

  return (
    <div>
      <button className="btn btn-back" onClick={() => router.push("/approvals")}>&larr; Inbox</button>

      {success && <div className="banner banner-success">{success}</div>}
      {error && <div className="banner banner-error">{error}</div>}

      <div className="cols cols-detail">
        <div className="detail-left-col">
          <DecisionPanel
            onSubmit={handleDecide}
            alreadyDecided={!isPending}
            decisionResult={approval.status}
          />

          <MetadataCard
            created={approval.created_at}
            decidedAt={approval.decided_at}
            decidedBy={approval.decided_by}
            channels={channels}
            workflowId={approval.external_workflow_id}
            callbackUrl={approval.callback_url}
            sourceSystem={approval.source_system}
            callbackStatus={callbackStatus}
          />

          <AuditCard events={approval.audit_events} />
        </div>

        <div className="hero-card">
          <div className="hero-title-row">
            <h1 className="hero-title">{approval.title}</h1>
            <StatusBadge status={approval.status} />
          </div>

          {!isPending && approval.decided_by && (
            <div className="decided-by-text">
              <span className="decided-by-label">{approval.status === "approved" ? "Approved" : "Rejected"} by</span>
              <span className="decided-by-name">{approval.decided_by}</span>
              <span className="decided-by-time">on {fmtTime(approval.decided_at)}</span>
            </div>
          )}

          <div className="hero-summary-block">
            <div className={`summary-chip${approval.auto_summarized ? "" : " workflow"}`}>
              {approval.auto_summarized ? "AI summary" : "Workflow summary"}
            </div>
            {approval.human_summary}
          </div>

          <div className="hero-badge-row">
            <RiskBadge level={approval.risk_level} />
            {approval.recommended_action && <span className="badge badge-action">{approval.recommended_action}</span>}
            {approval.source_system && <span className="badge badge-source">{approval.source_system}</span>}
          </div>

          <KeyFacts facts={approval.key_facts} extractedFacts={keyFactsFromPayload} />

          <JsonBlock data={approval.raw_payload} />
        </div>
      </div>
    </div>
  );
}
