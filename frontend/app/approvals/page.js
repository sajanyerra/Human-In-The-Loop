"use client";

import { useState, useEffect } from "react";
import { fetchApprovals } from "../../lib/api";
import ApprovalCard from "../components/ApprovalCard";
import FilterPanel from "../components/FilterPanel";

const PAGE_SIZE = 20;

export default function InboxPage() {
  const [activeTab, setActiveTab] = useState("pending");
  const [sourceSystem, setSourceSystem] = useState("");
  const [riskLevel, setRiskLevel] = useState("");
  const [search, setSearch] = useState("");
  const [sortBy, setSortBy] = useState("newest");
  const [approvals, setApprovals] = useState([]);
  const [counts, setCounts] = useState({});
  const [sourceOptions, setSourceOptions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [visibleCount, setVisibleCount] = useState(PAGE_SIZE);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const [results, all, pending, approved, rejected] = await Promise.all([
        fetchApprovals({ status: activeTab || undefined, source_system: sourceSystem || undefined, risk_level: riskLevel || undefined }),
        fetchApprovals({}),
        fetchApprovals({ status: "pending" }),
        fetchApprovals({ status: "approved" }),
        fetchApprovals({ status: "rejected" }),
      ]);
      setApprovals(results);
      setCounts({ all: all.length, pending: pending.length, approved: approved.length, rejected: rejected.length });
      const sources = new Set(all.map((a) => a.source_system).filter(Boolean));
      setSourceOptions([...sources].sort());
      setVisibleCount(PAGE_SIZE);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, [activeTab, sourceSystem, riskLevel]);

  const filteredApprovals = approvals.filter(a =>
    (a.title + " " + a.human_summary).toLowerCase().includes(search.toLowerCase())
  );

  const sortedApprovals = [...filteredApprovals].sort((a, b) => {
    const dateA = new Date(a.created_at + "Z").getTime();
    const dateB = new Date(b.created_at + "Z").getTime();
    return sortBy === "newest" ? dateB - dateA : dateA - dateB;
  });

  const paginatedApprovals = sortedApprovals.slice(0, visibleCount);

  const hasMore = visibleCount < sortedApprovals.length;

  const loadMore = () => {
    setVisibleCount((prev) => prev + PAGE_SIZE);
  };

  const isEmptyState = !loading && sortedApprovals.length === 0;
  const hasActiveFilters = search || sourceSystem || riskLevel;

  return (
    <div className="cols cols-inbox">
      <FilterPanel
        activeTab={activeTab}
        onTabChange={(tab) => { setActiveTab(tab); setSourceSystem(""); setRiskLevel(""); }}
        counts={counts}
        sourceSystem={sourceSystem}
        onSourceChange={setSourceSystem}
        riskLevel={riskLevel}
        onRiskChange={setRiskLevel}
        sourceOptions={sourceOptions}
      />

      <div className="cards-list">
        {error && (
          <div className="error-banner">
            <div className="error-banner-text">
              <span className="error-icon">!</span>
              <span>Failed to load approvals: {error}</span>
            </div>
            <button className="btn btn-retry" onClick={load}>Retry</button>
          </div>
        )}

        <div className="search-sort-row">
          <input
            type="text"
            className="search-input"
            placeholder="Search approvals..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <select className="sort-select" value={sortBy} onChange={(e) => setSortBy(e.target.value)}>
            <option value="newest">Newest first</option>
            <option value="oldest">Oldest first</option>
          </select>
        </div>

        {loading ? (
          <div className="loading-skeletons">
            <div className="skeleton-card" />
            <div className="skeleton-card" />
            <div className="skeleton-card" />
          </div>
        ) : isEmptyState ? (
          <div className="empty-state">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
              <path d="M9 12h6M12 9v6" strokeLinecap="round" />
              <rect x="3" y="5" width="18" height="14" rx="3" />
            </svg>
            <h3>
              {hasActiveFilters 
                ? "No matching approvals" 
                : search 
                  ? "No matches found" 
                  : activeTab === "pending" 
                    ? "All caught up" 
                    : "No results"}
            </h3>
            <p>
              {hasActiveFilters
                ? "Try adjusting your filters or search query."
                : search 
                  ? "No approvals match this search." 
                  : activeTab === "pending" 
                    ? "No approvals waiting for review." 
                    : "Nothing matches this filter."}
            </p>
          </div>
        ) : (
          <>
            {paginatedApprovals.map((a) => <ApprovalCard key={a.id} approval={a} />)}
            {hasMore && (
              <button className="btn btn-load-more" onClick={loadMore}>
                Load more ({sortedApprovals.length - visibleCount} remaining)
              </button>
            )}
          </>
        )}
      </div>
    </div>
  );
}
