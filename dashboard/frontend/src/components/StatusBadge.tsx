import type { CopyDict } from "../i18n";

interface StatusBadgeProps {
  status: string;
  t: CopyDict;
  size?: "sm" | "md" | "lg";
}

export function StatusBadge({ status, t, size = "sm" }: StatusBadgeProps) {
  const label = t.statusLabels[status] || status;

  let style: React.CSSProperties = {
    backgroundColor: "var(--accent-slate-soft)",
    color: "var(--accent-slate)",
    borderColor: "transparent",
  };
  let dotColor = "var(--accent-slate)";

  if (status === "Submitted") {
    style = {
      backgroundColor: "var(--accent-teal-soft)",
      color: "var(--accent-teal)",
      borderColor: "transparent",
    };
    dotColor = "var(--accent-teal)";
  } else if (
    status === "Under Consideration" ||
    status === "Calls" ||
    status === "Screening" ||
    status === "Interview" ||
    status === "Offer"
  ) {
    style = {
      backgroundColor: "var(--accent-teal)",
      color: "#fcfaf5",
      borderColor: "transparent",
    };
    dotColor = "#fcfaf5";
  } else if (status === "No Reply After Screen") {
    style = {
      backgroundColor: "var(--accent-amber-soft)",
      color: "var(--accent-amber)",
      borderColor: "var(--accent-ghost-border)",
    };
    dotColor = "var(--accent-amber)";
  } else if (status === "Scheduled") {
    style = {
      backgroundColor: "var(--accent-amber-soft)",
      color: "var(--accent-amber)",
      borderColor: "transparent",
    };
    dotColor = "var(--accent-amber)";
  } else if (status === "No Reply Yet") {
    style = {
      backgroundColor: "var(--accent-ghost-soft)",
      color: "var(--accent-ghost)",
      borderColor: "var(--accent-ghost-border)",
    };
    dotColor = "var(--accent-ghost)";
  } else if (status === "Bounced" || status === "Rejected") {
    style = {
      backgroundColor: "var(--accent-vermilion-soft)",
      color: "var(--accent-vermilion)",
      borderColor: "transparent",
    };
    dotColor = "var(--accent-vermilion)";
  }

  const sizeClass =
    size === "lg"
      ? "px-3 py-1 text-sm font-semibold"
      : size === "md"
      ? "px-2.5 py-0.5 text-xs font-semibold"
      : "px-2 py-0.5 text-xs font-medium";

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full whitespace-nowrap border ${sizeClass}`}
      style={style}
    >
      <span
        className="w-1.5 h-1.5 rounded-full shrink-0"
        style={{ backgroundColor: dotColor }}
        aria-hidden="true"
      />
      {label}
    </span>
  );
}
