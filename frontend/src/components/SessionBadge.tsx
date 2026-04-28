type SessionBadgeProps = {
  status: "active" | "finalized";
};

export function SessionBadge({ status }: SessionBadgeProps) {
  const className = `session-badge session-${status}`;
  return <span className={className}>{status}</span>;
}
