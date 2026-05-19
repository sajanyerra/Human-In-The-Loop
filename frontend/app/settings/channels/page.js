"use client";

import { useState, useEffect } from "react";
import { fetchChannels } from "../../../lib/api";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const PROVIDERS = [
  { id: "slack", label: "Slack", desc: "Send approval notifications to a Slack channel via incoming webhook.", envKey: "HITL_SLACK_WEBHOOK_URL" },
  { id: "teams", label: "Microsoft Teams", desc: "Send approval notifications to a Teams channel via incoming webhook.", envKey: "HITL_TEAMS_WEBHOOK_URL" },
  { id: "email", label: "Email", desc: "Send approval notifications via SMTP.", envKey: "HITL_SMTP_HOST" },
];

export default function ChannelsSettingsPage() {
  const [providers, setProviders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [testing, setTesting] = useState({});
  const [testResults, setTestResults] = useState({});
  const [lastSuccess, setLastSuccess] = useState({});

  useEffect(() => {
    fetchChannels().then((d) => setProviders(d.providers)).catch(() => {}).finally(() => setLoading(false));
  }, []);

  const handleTest = async (provider) => {
    setTesting((p) => ({ ...p, [provider]: true }));
    setTestResults((p) => ({ ...p, [provider]: null }));
    try {
      const res = await fetch(`${API_URL}/api/channels/test`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ provider, message: "Test notification from HITL Approval Layer" }),
      });

      const text = await res.text();
      let data;
      try {
        data = JSON.parse(text);
      } catch {
        data = { raw: text };
      }

      if (res.ok) {
        setTestResults((p) => ({ ...p, [provider]: { status: "sent" } }));
        setLastSuccess((p) => ({ ...p, [provider]: true }));
      } else {
        const errorMsg = data?.detail || data?.message || data?.error || "Request failed";
        setTestResults((p) => ({ ...p, [provider]: { status: "failed", error: errorMsg } }));
      }
    } catch (e) {
      setTestResults((p) => ({ ...p, [provider]: { status: "failed", error: e.message } }));
    } finally {
      setTesting((p) => ({ ...p, [provider]: false }));
    }
  };

  if (loading) {
    return <div className="empty-state"><p>Loading...</p></div>;
  }

  return (
    <div style={{ maxWidth: 640 }}>
      <div style={{ marginBottom: 32 }}>
        <h1 className="hero-title" style={{ marginBottom: 4 }}>Settings</h1>
        <p className="hero-meta-label" style={{ fontSize: "0.85rem", color: "var(--text-secondary)", lineHeight: 1.45, margin: 0 }}>
          Configure notification channels. Secrets are managed server-side via environment variables.
        </p>
      </div>

      {PROVIDERS.map((prov) => {
        const status = providers.find((p) => p.provider === prov.id) || { provider: prov.id, enabled: false, configured: false };
        const result = testResults[prov.id];
        const isConfigured = lastSuccess[prov.id] || status.configured;

        return (
          <div className="settings-card" key={prov.id}>
            <div className="settings-card-header">
              <div className="settings-card-title">{prov.label}</div>
              <span className={`settings-card-chip ${isConfigured ? "configured" : "unconfigured"}`}>
                {isConfigured ? "Configured" : "Not configured"}
              </span>
            </div>
            <p className="settings-card-desc">{prov.desc}</p>
            {!isConfigured && <p className="settings-card-hint">Set {prov.envKey}</p>}
            <button
              className={`settings-btn ${isConfigured ? "settings-btn-primary" : "settings-btn-neutral"}`}
              disabled={!isConfigured || testing[prov.id]}
              onClick={() => handleTest(prov.id)}
            >
              {testing[prov.id] ? "Sending..." : "Send Test"}
            </button>
            {result && (
              <div className={`test-feedback ${result.status === "sent" ? "test-feedback-ok" : "test-feedback-err"}`}>
                <span>{result.status === "sent" ? "\u2713" : "\u2717"}</span>
                {result.status === "sent" ? "Test sent successfully" : `Failed: ${result.error}`}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
