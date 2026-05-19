export default function StatusBadge({ status }) {
  const cls =
    status === "pending"
      ? "badge-pending"
      : status === "approved"
      ? "badge-approved"
      : "badge-rejected";

  return <span className={`badge ${cls}`}>{status}</span>;
}
