"use client";

import Link from "next/link";
import StatusBadge from "./StatusBadge";

export default function ApprovalCard({ approval }) {
  const time = new Date(approval.created_at + "Z").toLocaleString();

  return (
    <Link href={`/${approval.id}`} style={{ textDecoration: "none", color: "inherit" }}>
      <div className="approval-card">
        <div className="approval-card-top">
          <h3 className="approval-card-title">{approval.title}</h3>
          <StatusBadge status={approval.status} />
        </div>
        <p className="approval-card-summary">{approval.summary}</p>
        <div className="approval-card-meta">
          <span>{time}</span>
          {approval.decided_at && (
            <span>
              Decided: {new Date(approval.decided_at + "Z").toLocaleString()}
            </span>
          )}
        </div>
      </div>
    </Link>
  );
}
