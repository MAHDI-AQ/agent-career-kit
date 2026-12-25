import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  ResponsiveContainer,
  CartesianGrid,
  Cell,
  LabelList,
} from "recharts";
import { Clock, MailCheck } from "lucide-react";
import type { ApplicationRow, DashboardData } from "../types";
import type { CopyDict } from "../i18n";
import { StatusBadge } from "./StatusBadge";

interface TvOverviewProps {
  data: DashboardData;
  t: CopyDict;
  darkMode: boolean;
  onSelectRow: (row: ApplicationRow) => void;
}

export function TvOverview({ data, t, darkMode, onSelectRow }: TvOverviewProps) {
  const { kpis } = data;
  const inkAxis = darkMode ? "#cbd5e1" : "#334155";
  const gridColor = darkMode ? "#252e3d" : "#e3ddd0";
  const teal = darkMode ? "#2dd4bf" : "#0f766e";
  const vermilion = darkMode ? "#ef5a3c" : "#e44a2c";
  const amber = darkMode ? "#f59e0b" : "#d97706";
  const ghost = darkMode ? "#b8a382" : "#8b7355";
  const slate = "#64748b";

  const funnelRows = data.funnel
    .filter(
      (f) =>
        f.count > 0 ||
        f.stage === "Calls" ||
        f.stage === "Screening" ||
        f.stage === "Interview" ||
        f.stage === "Offer"
    )
    .map((f) => ({ ...f, label: t.statusLabels[f.stage] || f.stage }));

  const timelineRows = data.timeline_daily.map((d) => ({
    ...d,
    shortDate: d.date.slice(5),
  }));

  const stageFill = (stage: string) => {
    if (
      stage === "Submitted" ||
      stage === "Under Consideration" ||
      stage === "Calls" ||
      stage === "Screening" ||
      stage === "Interview" ||
      stage === "Offer"
    ) {
      return teal;
    }
    if (stage === "Scheduled" || stage === "No Reply After Screen") return amber;
    if (stage === "No Reply Yet") return ghost;
    if (stage === "Bounced" || stage === "Rejected") return vermilion;
    return slate;
  };

  const priorityRows = data.alerts.followup_due.slice(0, 6);
  const latestRows = data.applications.slice(0, 4);
  const appMap = new Map(data.applications.map((a) => [a.row_key, a]));

  const rejectedCount =
    kpis.rejected ?? data.funnel.find((f) => f.stage === "Rejected")?.count ?? 0;
  const callsCount = kpis.calls ?? 0;
  const screeningCount = kpis.screening ?? 0;
  const noReplyAfterScreenCount = kpis.no_reply_after_screen ?? 0;
  const activeContactCount =
    kpis.under_consideration + callsCount + screeningCount + kpis.interview + kpis.offer;
  const totalContactEvents =
    kpis.calls_and_screenings_total ?? activeContactCount + noReplyAfterScreenCount;
  const contactSub =
    noReplyAfterScreenCount > 0
      ? `${activeContactCount} ${t.kpiActiveShort} · ${noReplyAfterScreenCount} ${t.kpiNoReplyShort}`
      : t.kpiUnderReviewSub;

  const tvKpis = [
    { label: t.kpiTotal, value: kpis.total_applications, sub: `${kpis.unique_companies} ${t.kpiCompaniesSub}`, color: "var(--ink-primary)" },
    { label: t.kpiActive, value: kpis.active_pipeline, sub: t.kpiActiveSub, color: "var(--accent-teal)" },
    { label: t.kpiUnderReview, value: totalContactEvents, sub: contactSub, color: activeContactCount > 0 ? "var(--accent-teal)" : noReplyAfterScreenCount > 0 ? "var(--accent-amber)" : "var(--ink-primary)" },
    { label: t.kpiFollowupDue, value: kpis.followup_due, sub: t.kpiFollowupSub, color: kpis.followup_due > 0 ? "var(--accent-vermilion)" : "var(--ink-primary)" },
    { label: t.kpiGhosting, value: kpis.no_reply_yet ?? kpis.ghosting_risk, sub: `${kpis.ghost_days_threshold}+ ${t.kpiGhostingSub}`, color: "var(--accent-ghost)" },
    { label: t.kpiRejected, value: rejectedCount, sub: t.kpiRejectedSub, color: rejectedCount > 0 ? "var(--accent-vermilion)" : "var(--ink-primary)" },
  ];

  return (
    <div className="flex flex-col gap-5">
      {/* Oversized KPI Wallboard Bar */}
      <section
        className="rounded-2xl overflow-hidden grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-px"
        style={{
          backgroundColor: "var(--border-hairline)",
          border: "1px solid var(--border-hairline)",
        }}
      >
        {tvKpis.map((item) => (
          <div
            key={item.label}
            className="px-5 py-4 flex flex-col gap-1"
            style={{ backgroundColor: "var(--bg-surface)" }}
          >
            <span className="text-sm font-medium" style={{ color: "var(--ink-secondary)" }}>
              {item.label}
            </span>
            <span
              className="text-4xl font-bold tabular-nums tracking-tight leading-none"
              style={{ color: item.color }}
            >
              {item.value}
            </span>
            <span className="text-xs" style={{ color: "var(--ink-muted)" }}>
              {item.sub}
            </span>
          </div>
        ))}
      </section>

      {/* Main 2-column TV Wallboard Grid */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        {/* Left: Charts */}
        <div className="xl:col-span-6 flex flex-col gap-5">
          <div className="surface-panel rounded-2xl p-5">
            <h2 className="text-lg font-semibold mb-3" style={{ color: "var(--ink-primary)" }}>
              {t.chartFunnelTitle}
            </h2>
            <div className="w-full h-56" dir="ltr">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={funnelRows} layout="vertical" margin={{ top: 4, right: 44, left: 10, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke={gridColor} horizontal={false} />
                  <XAxis type="number" allowDecimals={false} tick={{ fill: inkAxis, fontSize: 15 }} axisLine={{ stroke: gridColor }} tickLine={false} />
                  <YAxis type="category" dataKey="label" width={180} interval={0} tick={{ fill: inkAxis, fontSize: 14 }} axisLine={false} tickLine={false} />
                  <Bar dataKey="count" radius={[0, 6, 6, 0]} barSize={26}>
                    {funnelRows.map((entry) => (
                      <Cell key={entry.stage} fill={stageFill(entry.stage)} />
                    ))}
                    <LabelList dataKey="count" position="right" fill={inkAxis} fontSize={14} fontWeight={600} />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="surface-panel rounded-2xl p-6">
            <h2 className="text-xl font-semibold mb-4" style={{ color: "var(--ink-primary)" }}>
              {t.chartTimelineTitle}
            </h2>
            <div className="w-full h-56" dir="ltr">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={timelineRows} margin={{ top: 22, right: 20, left: 0, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke={gridColor} vertical={false} />
                  <XAxis dataKey="shortDate" tick={{ fill: inkAxis, fontSize: 15 }} axisLine={{ stroke: gridColor }} tickLine={false} />
                  <YAxis allowDecimals={false} tick={{ fill: inkAxis, fontSize: 15 }} axisLine={false} tickLine={false} />
                  <Bar dataKey="count" fill={vermilion} radius={[6, 6, 0, 0]} maxBarSize={56}>
                    <LabelList dataKey="count" position="top" fill={inkAxis} fontSize={13} fontWeight={600} />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* Right: Priority Action Queue + Latest Submissions */}
        <div className="xl:col-span-6 flex flex-col gap-6">
          <div className="surface-panel rounded-2xl p-6 flex flex-col gap-4">
            <div className="flex items-center justify-between">
              <h2 className="text-xl font-semibold" style={{ color: "var(--ink-primary)" }}>
                {t.tvQueueTitle}
              </h2>
              <span
                className="font-mono-data text-sm font-semibold px-3 py-1 rounded-full"
                title={t.followupRuleTooltip}
                style={{
                  backgroundColor:
                    data.alerts.followup_due.length > 0
                      ? "var(--accent-vermilion-soft)"
                      : "var(--bg-sunken)",
                  color:
                    data.alerts.followup_due.length > 0
                      ? "var(--accent-vermilion)"
                      : "var(--ink-muted)",
                }}
              >
                {data.alerts.followup_due.length} {t.alertFollowupTab}
              </span>
            </div>

            {priorityRows.length === 0 ? (
              <div
                className="rounded-xl p-5 text-sm flex flex-col gap-1"
                style={{
                  backgroundColor: "var(--bg-sunken)",
                  border: "1px solid var(--border-hairline)",
                  color: "var(--ink-secondary)",
                }}
              >
                <span className="font-medium" style={{ color: "var(--ink-primary)" }}>
                  {t.noAlerts}
                </span>
                <span className="text-xs" style={{ color: "var(--ink-muted)" }}>
                  {t.followupRuleTooltip}
                </span>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {priorityRows.map((item) => (
                  <button
                    key={item.row_key}
                    type="button"
                    onClick={() => {
                      const full = appMap.get(item.row_key);
                      if (full) onSelectRow(full);
                    }}
                    className="text-start rounded-xl p-4 flex flex-col gap-1.5 cursor-pointer"
                    style={{
                      backgroundColor: "var(--bg-sunken)",
                      border: "1px solid var(--border-hairline)",
                    }}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-base font-semibold truncate" style={{ color: "var(--ink-primary)" }}>
                        {item.company}
                      </span>
                      <span
                        className="inline-flex items-center gap-1 font-mono-data text-sm font-semibold shrink-0 px-2 py-0.5 rounded"
                        title={t.followupRuleTooltip}
                        style={{
                          backgroundColor: "var(--accent-vermilion-soft)",
                          color: "var(--accent-vermilion)",
                        }}
                      >
                        <Clock className="w-3.5 h-3.5" />
                        {item.business_days_since_sent ?? 0} {t.workdaysShort}
                      </span>
                    </div>
                    <span className="text-sm truncate" style={{ color: "var(--ink-secondary)" }}>
                      {item.segment}
                    </span>
                    <div className="flex items-center gap-2 text-xs font-mono-data" style={{ color: "var(--ink-muted)" }}>
                      <span>{item.date_sent}</span>
                      <span>|</span>
                      <span>{item.channel}</span>
                      {item.status === "Scheduled" && (
                        <span
                          className="inline-flex items-center gap-1"
                          style={{ color: "var(--accent-amber)" }}
                        >
                          <MailCheck className="w-3.5 h-3.5" />
                          Email
                        </span>
                      )}
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="surface-panel rounded-2xl p-6 flex flex-col gap-3">
            <h2 className="text-xl font-semibold" style={{ color: "var(--ink-primary)" }}>
              {t.tvLatestTitle}
            </h2>
            <div className="divide-y" style={{ borderColor: "var(--border-hairline)" }}>
              {latestRows.map((row) => (
                <button
                  key={row.row_key}
                  type="button"
                  onClick={() => onSelectRow(row)}
                  className="w-full text-start py-3 flex items-center justify-between gap-4 cursor-pointer"
                  style={{ borderColor: "var(--border-hairline)" }}
                >
                  <div className="min-w-0">
                    <div className="text-base font-semibold truncate" style={{ color: "var(--ink-primary)" }}>
                      {row.company}
                    </div>
                    <div className="text-sm truncate" style={{ color: "var(--ink-secondary)" }}>
                      {row.segment} | {row.sub_city}
                    </div>
                  </div>
                  <div className="flex items-center gap-3 shrink-0">
                    <span className="font-mono-data text-sm" style={{ color: "var(--ink-muted)" }}>
                      {row.date_sent}
                    </span>
                    <StatusBadge status={row.status} t={t} size="md" />
                  </div>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>

      <p className="text-center text-sm font-mono-data" style={{ color: "var(--ink-muted)" }}>
        {t.tvLiveCaption} | {data.generated_at} {data.timezone}
      </p>
    </div>
  );
}
