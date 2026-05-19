"use client";

import { useState, useEffect } from "react";
import { fetchApprovals } from "../lib/api";
import ApprovalCard from "./components/ApprovalCard";

const TABS = [
  { key: "", label: "All" },
  { key: "pending", label: "Pending" },
  { key: "approved", label: "Approved" },
  { key: "rejected", label: "Rejected" },
];

export default function InboxPage() {
  const [activeTab, setActiveTab] = useState("pending");
  const [approvals, setApprovals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    fetchApprovals(activeTab || undefined)
      .then(setApprovals)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [activeTab]);

  return (
    <div className="container">
      <h1 className="page-title">Inbox</h1>
      <p className="page-subtitle">Review and act on approval requests.</p>

      <div className="tabs">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            className={`tab ${activeTab === tab.key ? "active" : ""}`}
            onClick={() => setActiveTab(tab.key)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {error && <div className="error-banner">{error}</div>}

      {loading ? (
        <div className="empty-state">
          <p>Loading...</p>
        </div>
      ) : approvals.length === 0 ? (
        <div className="empty-state">
          <p>No {activeTab || ""} approval requests found.</p>
        </div>
      ) : (
        approvals.map((a) => <ApprovalCard key={a.id} approval={a} />)
      )}
    </div>
  );
}
