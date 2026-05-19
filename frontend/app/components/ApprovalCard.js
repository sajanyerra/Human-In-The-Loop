"use client";

import Link from "next/link";
import StatusBadge from "./StatusBadge";
import RiskBadge from "./RiskBadge";
import ChannelBadge from "./ChannelBadge";

function parseChannels(raw) { try { return JSON.parse(raw); } catch { return []; } }

function relativeTime(iso) {
  try {
    const diff = Date.now() - new Date(iso + "Z").getTime();
    const sec = Math.floor(diff / 1000);
    if (sec < 60) return "just now";
    if (sec < 3600) return `${Math.floor(sec / 60)}m`;
    if (sec < 86400) return `${Math.floor(sec / 3600)}h`;
    if (sec < 604800) return `${Math.floor(sec / 86400)}d`;
    return new Date(iso + "Z").toLocaleDateString();
  } catch { return iso; }
}

export default function ApprovalCard({ approval }) {
  const channels = parseChannels(approval.preferred_channels || '["ui"]');

  return (
    <Link href={`/approvals/${approval.id}`} style={{ textDecoration: "none", color: "inherit" }}>
      <div className="approval-card">
        <div className="approval-card-top">
          <h3 className="approval-card-title">{approval.title}</h3>
          <div className="approval-card-right">
            <span className="approval-card-time">{relativeTime(approval.created_at)}</span>
            <StatusBadge status={approval.status} />
          </div>
        </div>
        <p className="approval-card-summary">{approval.human_summary}</p>
        <div className="approval-card-meta">
          <RiskBadge level={approval.risk_level} />
          {approval.recommended_action && <span className="badge badge-action">{approval.recommended_action}</span>}
          {approval.source_system && <span className="badge badge-source">{approval.source_system}</span>}
          <div className="channel-icons">
            {channels.filter((c) => c !== "ui").map((c) => <ChannelBadge key={c} channel={c} />)}
          </div>
        </div>
      </div>
    </Link>
  );
}
