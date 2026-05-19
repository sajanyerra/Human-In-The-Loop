"use client";

const TABS = [
  { key: "", label: "All" },
  { key: "pending", label: "Pending" },
  { key: "approved", label: "Approved" },
  { key: "rejected", label: "Rejected" },
  { key: "expired", label: "Expired" },
];
const RISK_OPTIONS = ["", "low", "medium", "high"];
const RISK_LABELS = { "": "Any risk level", low: "Low", medium: "Medium", high: "High" };

export default function FilterPanel({ activeTab, onTabChange, counts, sourceSystem, onSourceChange, riskLevel, onRiskChange, sourceOptions }) {
  return (
    <div className="filter-panel">
      <h2>Filter</h2>
      <div className="filter-pills-row">
        {TABS.map((tab) => (
          <button key={tab.key} className={`filter-pill ${activeTab === tab.key ? "active" : ""}`} onClick={() => onTabChange(tab.key)}>
            <span>{tab.label}</span>
            {counts[tab.key || "all"] !== undefined && <span className="filter-count">{counts[tab.key || "all"]}</span>}
          </button>
        ))}
      </div>

      <div className="filter-secondary">
        {sourceOptions.length > 0 && (
          <select className="filter-select" value={sourceSystem} onChange={(e) => onSourceChange(e.target.value)}>
            <option value="">All sources</option>
            {sourceOptions.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        )}
        <select className="filter-select" value={riskLevel} onChange={(e) => onRiskChange(e.target.value)}>
          {RISK_OPTIONS.map((r) => <option key={r} value={r}>{RISK_LABELS[r]}</option>)}
        </select>
      </div>
    </div>
  );
}
