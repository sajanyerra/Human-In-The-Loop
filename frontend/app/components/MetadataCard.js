import ChannelBadge from "./ChannelBadge";

function fmt(iso) { try { return new Date(iso + "Z").toLocaleString(); } catch { return iso; } }

export default function MetadataCard({ created, decidedAt, decidedBy, channels, workflowId, callbackUrl, sourceSystem, callbackStatus }) {
  return (
    <div className="meta-card">
      <h3>Details</h3>
      <div className="meta-row">
        <span className="meta-row-key">Created</span>
        <span className="meta-row-val">{fmt(created)}</span>
      </div>
      {decidedAt && (
        <div className="meta-row">
          <span className="meta-row-key">Decided</span>
          <span className="meta-row-val">{fmt(decidedAt)}</span>
        </div>
      )}
      {decidedBy && (
        <div className="meta-row">
          <span className="meta-row-key">Decided By</span>
          <span className="meta-row-val">{decidedBy}</span>
        </div>
      )}
      {sourceSystem && (
        <div className="meta-row">
          <span className="meta-row-key">Source</span>
          <span className="meta-row-val">{sourceSystem}</span>
        </div>
      )}
      {workflowId && (
        <div className="meta-row">
          <span className="meta-row-key">Workflow ID</span>
          <span className="meta-row-val">{workflowId}</span>
        </div>
      )}
      {channels && channels.length > 0 && (
        <div className="meta-row">
          <span className="meta-row-key">Channels</span>
          <span className="meta-row-val" style={{ display: "flex", gap: 4 }}>
            {channels.map((c) => <ChannelBadge key={c} channel={c} />)}
          </span>
        </div>
      )}
      {callbackStatus && (
        <div className="meta-row">
          <span className="meta-row-key">Callback</span>
          <span className="meta-row-val" style={{ display: "flex", alignItems: "center", gap: "6px" }}>
            <span className={`callback-dot ${callbackStatus.success ? "callback-dot-success" : "callback-dot-failure"}`} title={callbackStatus.detail} />
            <span style={{ fontSize: "0.75rem" }}>{fmt(callbackStatus.time)}</span>
          </span>
        </div>
      )}
      {!callbackStatus && callbackUrl && (
        <div className="meta-row">
          <span className="meta-row-key">Callback</span>
          <span className="meta-row-val" style={{ fontSize: "0.73rem" }}>{callbackUrl}</span>
        </div>
      )}
    </div>
  );
}
