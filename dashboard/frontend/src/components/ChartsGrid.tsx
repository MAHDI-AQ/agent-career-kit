import { useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  Cell,
  LabelList,
} from "recharts";
import type { DashboardData } from "../types";
import type { CopyDict } from "../i18n";

interface ChartsGridProps {
  data: DashboardData;
  t: CopyDict;
  darkMode: boolean;
  onSelectStatus?: (status: string) => void;
  onSelectRegion?: (region: string) => void;
  onSelectTrack?: (track: string) => void;
}

export function ChartsGrid({
  data,
  t,
  darkMode,
  onSelectStatus,
  onSelectRegion,
  onSelectTrack,
}: ChartsGridProps) {
  const [mixTab, setMixTab] = useState<"track" | "channel">("track");

  const inkAxis = darkMode ? "#a7b0be" : "#47505c";
  const gridColor = darkMode ? "#252e3d" : "#e3ddd0";
  const tooltipBg = darkMode ? "#181e27" : "#fcfaf5";
  const tooltipBorder = darkMode ? "#39465a" : "#c4bba8";
  const tooltipText = darkMode ? "#f2efe8" : "#14181e";

  const teal = darkMode ? "#2dd4bf" : "#0f766e";
  const vermilion = darkMode ? "#ef5a3c" : "#e44a2c";
  const amber = darkMode ? "#f59e0b" : "#d97706";
  const ghost = darkMode ? "#b8a382" : "#8b7355";
  const slate = "#64748b";
  const inkBar = darkMode ? "#cbd5e1" : "#2d3748";

  const funnelRows = data.funnel
    .filter(
      (f) =>
        f.count > 0 ||
        f.stage === "Calls" ||
        f.stage === "Screening" ||
        f.stage === "Interview" ||
        f.stage === "Offer"
    )
    .map((f) => ({
      ...f,
      label: t.statusLabels[f.stage] || f.stage,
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

  const regionRows = data.by_city.map((r) => ({
    ...r,
    label: t.regionLabels[r.name] || r.name,
  }));

  const trackRows = data.by_cv_track.map((r) => ({
    ...r,
    label: t.trackLabels[r.name] || r.name,
  }));

  const channelRows = data.by_channel.slice(0, 8).map((r) => ({
    ...r,
    label: r.name,
  }));

  const timelineRows = data.timeline_daily.map((d) => ({
    ...d,
    shortDate: d.date.slice(5),
  }));

  const tooltipStyle = {
    backgroundColor: tooltipBg,
    border: `1px solid ${tooltipBorder}`,
    borderRadius: "8px",
    color: tooltipText,
    fontSize: "12px",
  };

  return (
    <section
      aria-label={t.chartFunnelTitle}
      className="grid grid-cols-1 lg:grid-cols-2 gap-4"
    >
      {/* 1. Pipeline Funnel */}
      <div className="surface-panel rounded-xl p-4 flex flex-col gap-2 min-w-0">
        <div>
          <h3 className="text-sm font-semibold" style={{ color: "var(--ink-primary)" }}>
            {t.chartFunnelTitle}
          </h3>
          <p className="text-xs" style={{ color: "var(--ink-muted)" }}>
            {t.chartFunnelSub}
          </p>
        </div>
        <div className="w-full h-52" dir="ltr">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={funnelRows}
              layout="vertical"
              margin={{ top: 4, right: 34, left: 4, bottom: 4 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke={gridColor} horizontal={false} />
              <XAxis
                type="number"
                allowDecimals={false}
                tick={{ fill: inkAxis, fontSize: 11 }}
                axisLine={{ stroke: gridColor }}
                tickLine={false}
              />
              <YAxis
                type="category"
                dataKey="label"
                width={136}
                interval={0}
                tick={{ fill: inkAxis, fontSize: 11 }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "rgba(128,128,128,0.08)" }} />
              <Bar
                dataKey="count"
                radius={[0, 4, 4, 0]}
                barSize={18}
                onClick={(entry) => {
                  if (entry?.stage && onSelectStatus) onSelectStatus(String(entry.stage));
                }}
                style={{ cursor: onSelectStatus ? "pointer" : "default" }}
              >
                {funnelRows.map((entry) => (
                  <Cell key={entry.stage} fill={stageFill(entry.stage)} />
                ))}
                <LabelList dataKey="count" position="right" fill={inkAxis} fontSize={11} fontWeight={600} />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 2. Daily Submissions Timeline */}
      <div className="surface-panel rounded-xl p-4 flex flex-col gap-2 min-w-0">
        <div>
          <h3 className="text-sm font-semibold" style={{ color: "var(--ink-primary)" }}>
            {t.chartTimelineTitle}
          </h3>
          <p className="text-xs" style={{ color: "var(--ink-muted)" }}>
            {t.chartTimelineSub}
          </p>
        </div>
        <div className="w-full h-52" dir="ltr">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={timelineRows}
              margin={{ top: 18, right: 16, left: -12, bottom: 4 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke={gridColor} vertical={false} />
              <XAxis
                dataKey="shortDate"
                tick={{ fill: inkAxis, fontSize: 11 }}
                axisLine={{ stroke: gridColor }}
                tickLine={false}
              />
              <YAxis
                allowDecimals={false}
                tick={{ fill: inkAxis, fontSize: 11 }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                contentStyle={tooltipStyle}
                labelFormatter={(_label, payload) =>
                  payload?.[0]?.payload?.date ? String(payload[0].payload.date) : String(_label)
                }
                cursor={{ fill: "rgba(128,128,128,0.08)" }}
              />
              <Bar dataKey="count" fill={vermilion} radius={[4, 4, 0, 0]} maxBarSize={42}>
                <LabelList dataKey="count" position="top" fill={inkAxis} fontSize={11} fontWeight={600} />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 3. City & Work Mode */}
      <div className="surface-panel rounded-xl p-4 flex flex-col gap-2 min-w-0">
        <div>
          <h3 className="text-sm font-semibold" style={{ color: "var(--ink-primary)" }}>
            {t.chartRegionTitle}
          </h3>
          <p className="text-xs" style={{ color: "var(--ink-muted)" }}>
            {t.chartRegionSub}
          </p>
        </div>
        <div className="w-full h-48" dir="ltr">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={regionRows}
              layout="vertical"
              margin={{ top: 4, right: 34, left: 4, bottom: 4 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke={gridColor} horizontal={false} />
              <XAxis
                type="number"
                allowDecimals={false}
                tick={{ fill: inkAxis, fontSize: 11 }}
                axisLine={{ stroke: gridColor }}
                tickLine={false}
              />
              <YAxis
                type="category"
                dataKey="label"
                width={126}
                interval={0}
                tick={{ fill: inkAxis, fontSize: 11 }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "rgba(128,128,128,0.08)" }} />
              <Bar
                dataKey="count"
                fill={teal}
                radius={[0, 4, 4, 0]}
                barSize={20}
                onClick={(entry) => {
                  if (entry?.name && onSelectRegion) onSelectRegion(String(entry.name));
                }}
                style={{ cursor: onSelectRegion ? "pointer" : "default" }}
              >
                <LabelList dataKey="count" position="right" fill={inkAxis} fontSize={11} fontWeight={600} />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 4. Resume Track & Channel Mix */}
      <div className="surface-panel rounded-xl p-4 flex flex-col gap-2 min-w-0">
        <div className="flex items-center justify-between gap-2">
          <h3 className="text-sm font-semibold" style={{ color: "var(--ink-primary)" }}>
            {t.chartMixTitle}
          </h3>
          <div
            className="inline-flex rounded-lg p-0.5 text-xs"
            style={{
              backgroundColor: "var(--bg-sunken)",
              border: "1px solid var(--border-hairline)",
            }}
          >
            <button
              type="button"
              onClick={() => setMixTab("track")}
              className="px-2.5 py-1 rounded-md font-medium transition-colors cursor-pointer"
              style={{
                backgroundColor: mixTab === "track" ? "var(--bg-surface)" : "transparent",
                color: mixTab === "track" ? "var(--ink-primary)" : "var(--ink-muted)",
              }}
            >
              {t.chartMixTrack}
            </button>
            <button
              type="button"
              onClick={() => setMixTab("channel")}
              className="px-2.5 py-1 rounded-md font-medium transition-colors cursor-pointer"
              style={{
                backgroundColor: mixTab === "channel" ? "var(--bg-surface)" : "transparent",
                color: mixTab === "channel" ? "var(--ink-primary)" : "var(--ink-muted)",
              }}
            >
              {t.chartMixChannel}
            </button>
          </div>
        </div>
        <div className="w-full h-48" dir="ltr">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={mixTab === "track" ? trackRows : channelRows}
              layout="vertical"
              margin={{ top: 4, right: 34, left: 4, bottom: 4 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke={gridColor} horizontal={false} />
              <XAxis
                type="number"
                allowDecimals={false}
                tick={{ fill: inkAxis, fontSize: 11 }}
                axisLine={{ stroke: gridColor }}
                tickLine={false}
              />
              <YAxis
                type="category"
                dataKey="label"
                width={126}
                interval={0}
                tick={{ fill: inkAxis, fontSize: 11 }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "rgba(128,128,128,0.08)" }} />
              <Bar
                dataKey="count"
                fill={mixTab === "track" ? inkBar : amber}
                radius={[0, 4, 4, 0]}
                barSize={mixTab === "track" ? 22 : 14}
                onClick={(entry) => {
                  if (mixTab === "track" && entry?.name && onSelectTrack) {
                    onSelectTrack(String(entry.name));
                  }
                }}
                style={{ cursor: mixTab === "track" && onSelectTrack ? "pointer" : "default" }}
              >
                <LabelList dataKey="count" position="right" fill={inkAxis} fontSize={11} fontWeight={600} />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </section>
  );
}
