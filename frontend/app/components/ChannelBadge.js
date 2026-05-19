const ICONS = { slack: "\u2666", teams: "\u25C7", email: "\u2709" };
export default function ChannelBadge({ channel }) {
  if (!ICONS[channel]) return null;
  return <span className="channel-icon" title={channel}>{ICONS[channel]}</span>;
}
