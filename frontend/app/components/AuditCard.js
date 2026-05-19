export default function AuditCard({ events }) {
  if (!events || events.length === 0) return null;

  const reversedEvents = [...events].reverse();

  const getEventStyle = (eventType) => {
    switch (eventType) {
      case "created":
        return { dotClass: "audit-dot-neutral", iconClass: "audit-icon" };
      case "approved":
      case "callback_success":
        return { dotClass: "audit-dot-green", iconClass: "audit-icon-green" };
      case "rejected":
      case "callback_failure":
        return { dotClass: "audit-dot-red", iconClass: "audit-icon-red" };
      default:
        return { dotClass: "audit-dot-neutral", iconClass: "audit-icon" };
    }
  };

  const getEventIcon = (eventType) => {
    if (eventType === "created") return "○";
    if (eventType === "approved" || eventType === "callback_success") return "✓";
    if (eventType === "rejected" || eventType === "callback_failure") return "✗";
    return "•";
  };

  return (
    <div className="audit-card">
      <h3>Audit Trail</h3>
      {reversedEvents.map((evt, index) => {
        const { dotClass, iconClass } = getEventStyle(evt.event_type);
        const isMostRecent = index === 0;

        return (
          <div className={`audit-entry${isMostRecent ? " audit-entry-recent" : ""}`} key={evt.id}>
            <div className={`audit-dot ${dotClass}`}>
              <span className={`audit-icon-char ${iconClass}`}>{getEventIcon(evt.event_type)}</span>
            </div>
            <div className="audit-body">
              <div className="audit-label">{evt.event_type}</div>
              <div className="audit-text">{evt.detail}</div>
              <div className="audit-time">{new Date(evt.created_at + "Z").toLocaleString()}</div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
