export default function RiskBadge({ level }) {
  return <span className={`badge badge-risk-${level}`}>{level}</span>;
}
