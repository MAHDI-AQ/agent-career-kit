import { useState } from "react";
import { AlertTriangle, Clock, MailCheck, Filter } from "lucide-react";
import type { AlertBrief, AlertFilter, DashboardData } from "../types";
import type { CopyDict } from "../i18n";

interface ActionAlertsProps {
  alerts: DashboardData["alerts"];
  t: CopyDict;
  onOpenRow: (rowKey: string) => void;
  onFilterAlert: (filter: AlertFilter) => void;
}

type AlertTab = "followup_due" | "ghosting_risk" | "verify_sent";

export function ActionAlerts({ alerts, t, onOpenRow, onFilterAlert }: ActionAlertsProps) {
  const [tab, setTab] = useState<AlertTab>(
    alerts.followup_due.length > 0
      ? "followup_due"
      : alerts.verify_sent.length > 0
      ? "verify_sent"
      : "ghosting_risk"
  );

  const totalAlerts =
    alerts.followup_due.length + alerts.ghosting_risk.length + alerts.verify_sent.length;
  if (totalAlerts === 0) return null;

  const tabs: {
    id: AlertTab;
    label: string;
    count: number;
    icon: typeof Clock;
    tone: string;
    title?: string;
  }[] = [
    {
      id: "followup_due",
      label: t.alertFollowupTab,
      count: alerts.followup_due.length,
      icon: Clock,
      tone: "var(--accent-vermilion)",
      title: t.followupRuleTooltip,
    },
    {
      id: "ghosting_risk",
      label: t.alertGhostTab,
      count: alerts.ghosting_risk.length,
      icon: AlertTriangle,
      tone: "var(--accent-ghost)",
    },
    {
      id: "verify_sent",
      label: t.alertVerifyTab,
      count: alerts.verify_sent.length,
      icon: MailCheck,
      tone: "var(--accent-amber)",
    },
  ];

  const items: AlertBrief[] = alerts[tab];

  return (
    <section
      aria-label={t.alertsHeading}
      className="surface-panel rounded-xl p-4 flex flex-col gap-3"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="text-sm font-semibold me-2" style={{ color: "var(--ink-primary)" }}>
            {t.alertsHeading}
          </h2>
          <div className="flex flex-wrap items-center gap-1.5">
            {tabs.map((item) => {
              const Icon = item.icon;
              const active = tab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setTab(item.id)}
                  title={item.title}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium transition-colors cursor-pointer"
                  style={{
                    backgroundColor: active ? "var(--ink-primary)" : "var(--bg-sunken)",
                    color: active ? "var(--bg-canvas)" : "var(--ink-secondary)",
                    border: "1px solid var(--border-hairline)",
                  }}
                >
                  <Icon className="w-3.5 h-3.5" style={{ color: active ? "var(--bg-canvas)" : item.tone }} />
                  <span>{item.label}</span>
                  <span className="font-mono-data font-semibold">({item.count})</span>
                </button>
              );
            })}
          </div>
        </div>

        <button
          type="button"
          onClick={() => onFilterAlert(tab)}
          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-medium transition-colors cursor-pointer"
          style={{
            backgroundColor: "var(--bg-sunken)",
            color: "var(--ink-primary)",
            border: "1px solid var(--border-hairline)",
          }}
        >
          <Filter className="w-3.5 h-3.5" />
          <span>{t.filterByAlert}</span>
        </button>
      </div>

      {items.length === 0 ? (
        <p className="text-xs py-2" style={{ color: "var(--ink-muted)" }}>
          {t.noAlerts}
          {tab === "followup_due" ? ` (${t.kpiFollowupSub})` : ""}
        </p>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2">
          {items.map((row) => (
            <button
              key={`${tab}-${row.row_key}`}
              type="button"
              onClick={() => onOpenRow(row.row_key)}
              className="text-start rounded-lg px-3 py-2.5 transition-colors cursor-pointer flex flex-col gap-1 min-w-0"
              style={{
                backgroundColor: "var(--bg-sunken)",
                border: "1px solid var(--border-hairline)",
              }}
            >
              <div className="flex items-start justify-between gap-2 min-w-0">
                <span
                  className="text-xs font-semibold truncate"
                  style={{ color: "var(--ink-primary)" }}
                  title={row.company}
                >
                  {row.company}
                </span>
                <span
                  className="text-xs font-mono-data font-semibold shrink-0 px-1.5 py-0.5 rounded"
                  title={tab === "followup_due" ? t.followupRuleTooltip : undefined}
                  style={{
                    backgroundColor:
                      tab === "followup_due"
                        ? "var(--accent-vermilion-soft)"
                        : tab === "ghosting_risk"
                        ? "var(--accent-ghost-soft)"
                        : "var(--accent-amber-soft)",
                    color:
                      tab === "followup_due"
                        ? "var(--accent-vermilion)"
                        : tab === "ghosting_risk"
                        ? "var(--accent-ghost)"
                        : "var(--accent-amber)",
                  }}
                >
                  {tab === "followup_due"
                    ? `${row.business_days_since_sent ?? 0} ${t.workdaysShort}`
                    : `${row.days_since_sent ?? 0}${t.sentDaysAgo}`}
                </span>
              </div>
              <span className="text-xs truncate" style={{ color: "var(--ink-secondary)" }}>
                {row.segment}
              </span>
              <span className="text-xs font-mono-data truncate" style={{ color: "var(--ink-muted)" }}>
                {tab === "verify_sent"
                  ? row.raw_status
                  : `${row.date_sent} | ${row.channel}`}
              </span>
            </button>
          ))}
        </div>
      )}
    </section>
  );
}
