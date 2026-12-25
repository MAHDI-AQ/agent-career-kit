import type { AlertFilter, DashboardData } from "../types";
import type { CopyDict } from "../i18n";

interface KpiStripProps {
  kpis: DashboardData["kpis"];
  t: CopyDict;
  activeAlertFilter: AlertFilter;
  statusFilter: string;
  onSelectTotal: () => void;
  onSelectActive: () => void;
  onSelectUnderReview: () => void;
  onSelectRejected: () => void;
  onSelectAlert: (filter: AlertFilter) => void;
}

export function KpiStrip({
  kpis,
  t,
  activeAlertFilter,
  statusFilter,
  onSelectTotal,
  onSelectActive,
  onSelectUnderReview,
  onSelectRejected,
  onSelectAlert,
}: KpiStripProps) {
  const callsCount = kpis.calls ?? 0;
  const screeningCount = kpis.screening ?? 0;
  const noReplyAfterScreenCount = kpis.no_reply_after_screen ?? 0;
  const activeContactCount =
    kpis.under_consideration + callsCount + screeningCount + kpis.interview + kpis.offer;
  const inMotionCount =
    kpis.calls_and_screenings_total ?? activeContactCount + noReplyAfterScreenCount;
  const rejectedCount = kpis.rejected ?? 0;
  const noReplyYetCount = kpis.no_reply_yet ?? kpis.ghosting_risk;
  const contactSub =
    noReplyAfterScreenCount > 0
      ? `${activeContactCount} ${t.kpiActiveShort} · ${noReplyAfterScreenCount} ${t.kpiNoReplyShort}`
      : t.kpiUnderReviewSub;

  const cells = [
    {
      id: "total",
      label: t.kpiTotal,
      value: kpis.total_applications,
      sub: `${kpis.unique_companies} ${t.kpiCompaniesSub}`,
      tone: "default" as const,
      selected: statusFilter === "all" && activeAlertFilter === "all",
      onClick: onSelectTotal,
    },
    {
      id: "active",
      label: t.kpiActive,
      value: kpis.active_pipeline,
      sub: `${kpis.submitted} ${t.statusLabels.Submitted.toLowerCase()} / ${kpis.scheduled} ${t.statusLabels.Scheduled.toLowerCase()}`,
      tone: "teal" as const,
      selected: statusFilter === "active",
      onClick: onSelectActive,
    },
    {
      id: "review",
      label: t.kpiUnderReview,
      value: inMotionCount,
      sub: contactSub,
      tone:
        activeContactCount > 0
          ? ("teal" as const)
          : noReplyAfterScreenCount > 0
          ? ("amber" as const)
          : ("default" as const),
      selected: statusFilter === "in_motion",
      onClick: onSelectUnderReview,
    },
    {
      id: "followup",
      label: t.kpiFollowupDue,
      value: kpis.followup_due,
      sub: t.kpiFollowupSub,
      title: t.followupRuleTooltip,
      tone: kpis.followup_due > 0 ? ("vermilion" as const) : ("default" as const),
      selected: activeAlertFilter === "followup_due",
      onClick: () => onSelectAlert(activeAlertFilter === "followup_due" ? "all" : "followup_due"),
    },
    {
      id: "ghost",
      label: t.kpiGhosting,
      value: noReplyYetCount,
      sub: `${kpis.ghost_days_threshold}+ ${t.kpiGhostingSub}`,
      tone: noReplyYetCount > 0 ? ("ghost" as const) : ("default" as const),
      selected: activeAlertFilter === "ghosting_risk" || statusFilter === "No Reply Yet",
      onClick: () => onSelectAlert(activeAlertFilter === "ghosting_risk" ? "all" : "ghosting_risk"),
    },
    {
      id: "rejected",
      label: t.kpiRejected,
      value: rejectedCount,
      sub: t.kpiRejectedSub,
      tone: rejectedCount > 0 ? ("vermilion" as const) : ("default" as const),
      selected: statusFilter === "Rejected",
      onClick: onSelectRejected,
    },
    {
      id: "qa",
      label: t.kpiQaLogged,
      value: kpis.saved_answers_logged,
      sub: `${kpis.cover_letters_attached} ${t.kpiQaSub}`,
      tone: "default" as const,
      selected: activeAlertFilter === "has_answers",
      onClick: () => onSelectAlert(activeAlertFilter === "has_answers" ? "all" : "has_answers"),
    },
  ];

  const toneColor = (tone: "default" | "teal" | "vermilion" | "amber" | "ghost") => {
    if (tone === "teal") return "var(--accent-teal)";
    if (tone === "vermilion") return "var(--accent-vermilion)";
    if (tone === "amber") return "var(--accent-amber)";
    if (tone === "ghost") return "var(--accent-ghost)";
    return "var(--ink-primary)";
  };

  return (
    <section
      aria-label={t.kpiTotal}
      className="rounded-xl overflow-hidden grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-px"
      style={{
        backgroundColor: "var(--border-hairline)",
        border: "1px solid var(--border-hairline)",
      }}
    >
      {cells.map((cell) => (
        <button
          key={cell.id}
          type="button"
          onClick={cell.onClick}
          title={"title" in cell ? cell.title : undefined}
          className="text-start px-4 py-3.5 transition-colors cursor-pointer flex flex-col justify-between gap-1 min-w-0"
          style={{
            backgroundColor: cell.selected ? "var(--bg-sunken)" : "var(--bg-surface)",
          }}
        >
          <span
            className="text-xs font-medium truncate"
            style={{ color: "var(--ink-secondary)" }}
          >
            {cell.label}
          </span>
          <span
            className="text-2xl sm:text-3xl font-semibold tabular-nums tracking-tight leading-none mt-1"
            style={{ color: toneColor(cell.tone) }}
          >
            {cell.value}
          </span>
          <span
            className="text-xs truncate mt-1"
            style={{ color: "var(--ink-muted)" }}
          >
            {cell.sub}
          </span>
        </button>
      ))}
    </section>
  );
}
