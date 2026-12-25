import { useMemo, useState } from "react";
import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  flexRender,
  createColumnHelper,
  type SortingState,
} from "@tanstack/react-table";
import {
  Search,
  ArrowUpDown,
  FileText,
  MessageSquareText,
  Clock,
  AlertTriangle,
  MailCheck,
  RotateCcw,
} from "lucide-react";
import type { AlertFilter, ApplicationRow } from "../types";
import type { CopyDict } from "../i18n";
import { StatusBadge } from "./StatusBadge";

interface ApplicationsTableProps {
  applications: ApplicationRow[];
  t: CopyDict;
  search: string;
  onSearchChange: (val: string) => void;
  statusFilter: string;
  onStatusFilterChange: (val: string) => void;
  regionFilter: string;
  onRegionFilterChange: (val: string) => void;
  trackFilter: string;
  onTrackFilterChange: (val: string) => void;
  alertFilter: AlertFilter;
  onAlertFilterChange: (val: AlertFilter) => void;
  onResetFilters: () => void;
  onSelectRow: (row: ApplicationRow) => void;
  selectedRowKey: string | null;
}

const columnHelper = createColumnHelper<ApplicationRow>();

export function ApplicationsTable({
  applications,
  t,
  search,
  onSearchChange,
  statusFilter,
  onStatusFilterChange,
  regionFilter,
  onRegionFilterChange,
  trackFilter,
  onTrackFilterChange,
  alertFilter,
  onAlertFilterChange,
  onResetFilters,
  onSelectRow,
  selectedRowKey,
}: ApplicationsTableProps) {
  const [sorting, setSorting] = useState<SortingState>([
    { id: "date_sent", desc: true },
  ]);

  const filteredData = useMemo(() => {
    const q = search.trim().toLowerCase();
    return applications.filter((row) => {
      if (statusFilter === "active") {
        if (
          !["Submitted", "Under Consideration", "Calls", "Screening", "Interview", "Offer", "Scheduled"].includes(
            row.status
          )
        ) {
          return false;
        }
      } else if (statusFilter === "in_motion") {
        if (
          ![
            "Under Consideration",
            "Calls",
            "Screening",
            "No Reply After Screen",
            "Interview",
            "Offer",
          ].includes(row.status)
        ) {
          return false;
        }
      } else if (statusFilter !== "all" && row.status !== statusFilter) {
        return false;
      }

      if (regionFilter !== "all" && row.region_bucket !== regionFilter) {
        return false;
      }

      if (trackFilter !== "all" && row.cv_track !== trackFilter) {
        return false;
      }

      if (alertFilter === "followup_due" && !row.followup_due) return false;
      if (alertFilter === "ghosting_risk" && !row.ghosting_risk) return false;
      if (alertFilter === "verify_sent" && !row.verify_sent) return false;
      if (alertFilter === "has_answers" && !row.has_answers) return false;

      if (q) {
        const qaBlob = row.answers_entry
          ? row.answers_entry.qa_pairs.map((p) => `${p.question} ${p.answer}`).join(" ")
          : "";
        const haystack = [
          row.company,
          row.segment,
          row.angle,
          row.raw_city,
          row.region_bucket,
          row.cv_id,
          row.cover_letter_id,
          row.channel,
          row.raw_status,
          row.notes,
          qaBlob,
        ]
          .join(" ")
          .toLowerCase();
        if (!haystack.includes(q)) return false;
      }

      return true;
    });
  }, [applications, search, statusFilter, regionFilter, trackFilter, alertFilter]);

  const hasActiveFilter =
    search.trim() !== "" ||
    statusFilter !== "all" ||
    regionFilter !== "all" ||
    trackFilter !== "all" ||
    alertFilter !== "all";

  const columns = useMemo(
    () => [
      columnHelper.accessor("company", {
        header: t.colCompany,
        cell: (info) => {
          const row = info.row.original;
          return (
            <div className="min-w-0 max-w-[240px]">
              <div
                className="font-semibold text-sm truncate"
                style={{ color: "var(--ink-primary)" }}
                title={row.company}
              >
                {row.company}
              </div>
              <div
                className="text-xs truncate"
                style={{ color: "var(--ink-muted)" }}
                title={row.segment}
              >
                {row.segment}
              </div>
            </div>
          );
        },
      }),
      columnHelper.accessor("angle", {
        header: t.colRole,
        cell: (info) => (
          <div
            className="text-xs max-w-[260px] line-clamp-2 leading-relaxed"
            style={{ color: "var(--ink-secondary)" }}
            title={info.getValue()}
          >
            {info.getValue()}
          </div>
        ),
      }),
      columnHelper.accessor("status", {
        header: t.colStatus,
        cell: (info) => {
          const row = info.row.original;
          return (
            <div className="flex flex-col items-start gap-1">
              <StatusBadge status={row.status} t={t} />
              <div className="flex flex-wrap items-center gap-1">
                {row.followup_due && (
                  <span
                    className="inline-flex items-center gap-1 text-[11px] font-mono-data font-medium px-1.5 py-0.5 rounded"
                    title={t.followupRuleTooltip}
                    style={{
                      backgroundColor: "var(--accent-vermilion-soft)",
                      color: "var(--accent-vermilion)",
                    }}
                  >
                    <Clock className="w-3 h-3" />
                    {row.business_days_since_sent ?? 0} {t.workdaysShort}
                  </span>
                )}
                {row.verify_sent && (
                  <span
                    className="inline-flex items-center gap-1 text-[11px] font-medium px-1.5 py-0.5 rounded"
                    style={{
                      backgroundColor: "var(--accent-amber-soft)",
                      color: "var(--accent-amber)",
                    }}
                  >
                    <MailCheck className="w-3 h-3" />
                    Email
                  </span>
                )}
                {row.has_answers && (
                  <span
                    className="inline-flex items-center gap-1 text-[11px] font-mono-data font-medium px-1.5 py-0.5 rounded"
                    style={{
                      backgroundColor: "var(--bg-sunken)",
                      color: "var(--ink-secondary)",
                    }}
                  >
                    <MessageSquareText className="w-3 h-3" />
                    {row.answers_count} Q&A
                  </span>
                )}
              </div>
            </div>
          );
        },
      }),
      columnHelper.accessor("sub_city", {
        header: t.colLocation,
        cell: (info) => {
          const row = info.row.original;
          return (
            <div className="whitespace-nowrap">
              <div className="text-xs font-medium" style={{ color: "var(--ink-primary)" }}>
                {row.sub_city}
              </div>
              <div className="text-[11px]" style={{ color: "var(--ink-muted)" }}>
                {t.regionLabels[row.region_bucket] || row.region_bucket}
              </div>
            </div>
          );
        },
      }),
      columnHelper.accessor("cv_id", {
        header: t.colTrackCv,
        cell: (info) => {
          const row = info.row.original;
          const shortCv = row.cv_id && row.cv_id !== "-" ? row.cv_id.split("-v")[0] : "-";
          return (
            <div className="whitespace-nowrap">
              <div className="text-xs font-medium" style={{ color: "var(--ink-secondary)" }}>
                {t.trackLabels[row.cv_track] || row.cv_track}
              </div>
              <div className="flex items-center gap-1.5 mt-0.5">
                <span className="text-[11px] font-mono-data" style={{ color: "var(--ink-muted)" }}>
                  {shortCv}
                </span>
                {row.cl_meta && (
                  <span
                    className="inline-flex items-center gap-0.5 text-[10px] font-mono-data px-1 py-0.2 rounded"
                    style={{
                      backgroundColor: "var(--accent-teal-soft)",
                      color: "var(--accent-teal)",
                    }}
                    title={row.cover_letter_id}
                  >
                    <FileText className="w-2.5 h-2.5" />
                    CL
                  </span>
                )}
              </div>
            </div>
          );
        },
      }),
      columnHelper.accessor("channel", {
        header: t.colChannel,
        cell: (info) => (
          <span
            className="text-xs whitespace-nowrap"
            style={{ color: "var(--ink-secondary)" }}
          >
            {info.getValue()}
          </span>
        ),
      }),
      columnHelper.accessor("date_sent", {
        header: t.colSent,
        cell: (info) => (
          <span
            className="text-xs font-mono-data whitespace-nowrap"
            style={{ color: "var(--ink-primary)" }}
          >
            {info.getValue() || "-"}
          </span>
        ),
      }),
      columnHelper.accessor("followup_date", {
        header: t.colFollowup,
        cell: (info) => {
          const row = info.row.original;
          return (
            <span
              className="text-xs font-mono-data whitespace-nowrap"
              title={row.followup_eligible ? t.followupRuleTooltip : t.followupNotEligible}
              style={{
                color: row.followup_due
                  ? "var(--accent-vermilion)"
                  : row.followup_eligible
                  ? "var(--ink-secondary)"
                  : "var(--ink-muted)",
                fontWeight: row.followup_due ? 600 : 400,
                opacity: row.followup_eligible ? 1 : 0.65,
              }}
            >
              {info.getValue() || "-"}
            </span>
          );
        },
      }),
    ],
    [t]
  );

  const table = useReactTable({
    data: filteredData,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });

  const regions = useMemo(
    () => Array.from(new Set(applications.map((a) => a.region_bucket))).sort(),
    [applications]
  );

  const tracks = useMemo(
    () =>
      Array.from(new Set(applications.map((a) => a.cv_track).filter((x) => x !== "None"))).sort(),
    [applications]
  );

  const selectStyle: React.CSSProperties = {
    backgroundColor: "var(--bg-sunken)",
    color: "var(--ink-primary)",
    border: "1px solid var(--border-hairline)",
  };

  return (
    <section
      aria-label={t.ledgerHeading}
      className="surface-panel rounded-xl overflow-hidden flex flex-col"
    >
      {/* Header + Search + Filters */}
      <div
        className="p-4 flex flex-col gap-3"
        style={{ borderBottom: "1px solid var(--border-hairline)" }}
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-baseline gap-2.5">
            <h2 className="text-base font-semibold" style={{ color: "var(--ink-primary)" }}>
              {t.ledgerHeading}
            </h2>
            <span className="text-xs font-mono-data" style={{ color: "var(--ink-muted)" }}>
              {t.showingOf} {filteredData.length} / {applications.length}
            </span>
          </div>

          {hasActiveFilter && (
            <button
              type="button"
              onClick={onResetFilters}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-medium cursor-pointer transition-colors"
              style={{
                backgroundColor: "var(--bg-sunken)",
                color: "var(--ink-primary)",
                border: "1px solid var(--border-hairline)",
              }}
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>{t.clearFilters}</span>
            </button>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-12 gap-2.5">
          {/* Search box */}
          <div className="relative md:col-span-5">
            <Search
              className="w-4 h-4 absolute top-1/2 -translate-y-1/2 start-3 pointer-events-none"
              style={{ color: "var(--ink-muted)" }}
            />
            <input
              type="search"
              value={search}
              onChange={(e) => onSearchChange(e.target.value)}
              placeholder={t.searchPlaceholder}
              className="w-full rounded-lg ps-9 pe-3 py-2 text-sm"
              style={{
                backgroundColor: "var(--bg-sunken)",
                color: "var(--ink-primary)",
                border: "1px solid var(--border-hairline)",
              }}
            />
          </div>

          {/* Filter dropdowns */}
          <div className="md:col-span-7 grid grid-cols-2 sm:grid-cols-4 gap-2">
            <select
              aria-label={t.filterStatus}
              value={statusFilter}
              onChange={(e) => onStatusFilterChange(e.target.value)}
              className="rounded-lg px-2.5 py-2 text-xs font-medium min-w-0"
              style={selectStyle}
            >
              <option value="all">{t.filterStatus}: {t.filterAll}</option>
              <option value="active">{t.filterActive}</option>
              <option value="Submitted">{t.statusLabels.Submitted}</option>
              <option value="Under Consideration">{t.statusLabels["Under Consideration"]}</option>
              <option value="Calls">{t.statusLabels.Calls}</option>
              <option value="Screening">{t.statusLabels.Screening}</option>
              <option value="No Reply After Screen">{t.statusLabels["No Reply After Screen"]}</option>
              <option value="Interview">{t.statusLabels.Interview}</option>
              <option value="Offer">{t.statusLabels.Offer}</option>
              <option value="Scheduled">{t.statusLabels.Scheduled}</option>
              <option value="No Reply Yet">{t.statusLabels["No Reply Yet"]}</option>
              <option value="Rejected">{t.statusLabels.Rejected}</option>
              <option value="Bounced">{t.statusLabels.Bounced}</option>
              <option value="Skipped">{t.statusLabels.Skipped}</option>
            </select>

            <select
              aria-label={t.filterRegion}
              value={regionFilter}
              onChange={(e) => onRegionFilterChange(e.target.value)}
              className="rounded-lg px-2.5 py-2 text-xs font-medium min-w-0"
              style={selectStyle}
            >
              <option value="all">{t.filterRegion}: {t.filterAll}</option>
              {regions.map((r) => (
                <option key={r} value={r}>
                  {t.regionLabels[r] || r}
                </option>
              ))}
            </select>

            <select
              aria-label={t.filterTrack}
              value={trackFilter}
              onChange={(e) => onTrackFilterChange(e.target.value)}
              className="rounded-lg px-2.5 py-2 text-xs font-medium min-w-0"
              style={selectStyle}
            >
              <option value="all">{t.filterTrack}: {t.filterAll}</option>
              {tracks.map((tr) => (
                <option key={tr} value={tr}>
                  {t.trackLabels[tr] || tr}
                </option>
              ))}
            </select>

            <select
              aria-label={t.filterAlerts}
              value={alertFilter}
              onChange={(e) => onAlertFilterChange(e.target.value as AlertFilter)}
              className="rounded-lg px-2.5 py-2 text-xs font-medium min-w-0"
              style={selectStyle}
            >
              <option value="all">{t.filterAlerts}: {t.filterAll}</option>
              <option value="followup_due">{t.alertFollowupTab}</option>
              <option value="ghosting_risk">{t.alertGhostTab}</option>
              <option value="verify_sent">{t.alertVerifyTab}</option>
              <option value="has_answers">{t.filterHasQa}</option>
            </select>
          </div>
        </div>
      </div>

      {/* Empty state */}
      {filteredData.length === 0 ? (
        <div className="p-10 text-center flex flex-col items-center gap-2">
          <p className="text-sm font-semibold" style={{ color: "var(--ink-primary)" }}>
            {t.emptyMatches}
          </p>
          <p className="text-xs max-w-md" style={{ color: "var(--ink-muted)" }}>
            {t.emptyMatchesHint}
          </p>
          {hasActiveFilter && (
            <button
              type="button"
              onClick={onResetFilters}
              className="mt-2 px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer"
              style={{
                backgroundColor: "var(--ink-primary)",
                color: "var(--bg-canvas)",
              }}
            >
              {t.clearFilters}
            </button>
          )}
        </div>
      ) : (
        <>
          {/* Mobile stacked cards (< 768px) */}
          <div className="md:hidden divide-y" style={{ borderColor: "var(--border-hairline)" }}>
            {table.getRowModel().rows.map((r) => {
              const row = r.original;
              const isSelected = row.row_key === selectedRowKey;
              return (
                <button
                  key={row.row_key}
                  type="button"
                  onClick={() => onSelectRow(row)}
                  className="w-full text-start p-4 flex flex-col gap-2 cursor-pointer transition-colors"
                  style={{
                    backgroundColor: isSelected ? "var(--bg-sunken)" : "transparent",
                    borderColor: "var(--border-hairline)",
                  }}
                >
                  <div className="flex items-start justify-between gap-2 min-w-0">
                    <div className="min-w-0">
                      <div
                        className="text-sm font-semibold break-words"
                        style={{ color: "var(--ink-primary)" }}
                      >
                        {row.company}
                      </div>
                      <div
                        className="text-xs mt-0.5 break-words"
                        style={{ color: "var(--ink-muted)" }}
                      >
                        {row.segment}
                      </div>
                    </div>
                    <StatusBadge status={row.status} t={t} />
                  </div>

                  <p
                    className="text-xs leading-relaxed line-clamp-2"
                    style={{ color: "var(--ink-secondary)" }}
                  >
                    {row.angle}
                  </p>

                  <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                    <span
                      className="font-mono-data px-2 py-0.5 rounded"
                      style={{
                        backgroundColor: "var(--bg-sunken)",
                        color: "var(--ink-secondary)",
                      }}
                    >
                      {row.date_sent}
                    </span>
                    <span
                      className="px-2 py-0.5 rounded"
                      style={{
                        backgroundColor: "var(--bg-sunken)",
                        color: "var(--ink-secondary)",
                      }}
                    >
                      {row.sub_city}
                    </span>
                    <span
                      className="px-2 py-0.5 rounded"
                      style={{
                        backgroundColor: "var(--bg-sunken)",
                        color: "var(--ink-muted)",
                      }}
                    >
                      {row.channel}
                    </span>
                    {row.followup_due && (
                      <span
                        className="inline-flex items-center gap-1 font-mono-data font-semibold px-2 py-0.5 rounded"
                        title={t.followupRuleTooltip}
                        style={{
                          backgroundColor: "var(--accent-vermilion-soft)",
                          color: "var(--accent-vermilion)",
                        }}
                      >
                        <Clock className="w-3 h-3" />
                        {row.business_days_since_sent ?? 0} {t.workdaysShort}
                      </span>
                    )}
                    {row.ghosting_risk && !row.followup_due && (
                      <span
                        className="inline-flex items-center gap-1 font-mono-data font-medium px-2 py-0.5 rounded"
                        style={{
                          backgroundColor: "var(--accent-ghost-soft)",
                          color: "var(--accent-ghost)",
                        }}
                      >
                        <AlertTriangle className="w-3 h-3" />
                        {row.days_since_sent}d
                      </span>
                    )}
                    {row.has_answers && (
                      <span
                        className="inline-flex items-center gap-1 font-mono-data font-medium px-2 py-0.5 rounded"
                        style={{
                          backgroundColor: "var(--accent-teal-soft)",
                          color: "var(--accent-teal)",
                        }}
                      >
                        <MessageSquareText className="w-3 h-3" />
                        {row.answers_count} Q&A
                      </span>
                    )}
                  </div>
                </button>
              );
            })}
          </div>

          {/* Desktop & Tablet Table (>= 768px) */}
          <div className="hidden md:block overflow-x-auto">
            <table className="w-full border-collapse text-start">
              <thead>
                {table.getHeaderGroups().map((hg) => (
                  <tr
                    key={hg.id}
                    style={{
                      backgroundColor: "var(--bg-sunken)",
                      borderBottom: "1px solid var(--border-hairline)",
                    }}
                  >
                    {hg.headers.map((header) => (
                      <th
                        key={header.id}
                        className="px-4 py-2.5 text-start text-xs font-semibold whitespace-nowrap select-none"
                        style={{ color: "var(--ink-secondary)" }}
                      >
                        <button
                          type="button"
                          onClick={header.column.getToggleSortingHandler()}
                          className="inline-flex items-center gap-1 cursor-pointer"
                        >
                          {flexRender(header.column.columnDef.header, header.getContext())}
                          <ArrowUpDown className="w-3 h-3 opacity-60" />
                        </button>
                      </th>
                    ))}
                  </tr>
                ))}
              </thead>
              <tbody>
                {table.getRowModel().rows.map((r) => {
                  const row = r.original;
                  const isSelected = row.row_key === selectedRowKey;
                  return (
                    <tr
                      key={row.row_key}
                      tabIndex={0}
                      role="button"
                      onClick={() => onSelectRow(row)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" || e.key === " ") {
                          e.preventDefault();
                          onSelectRow(row);
                        }
                      }}
                      className="cursor-pointer transition-colors"
                      style={{
                        backgroundColor: isSelected ? "var(--bg-sunken)" : "transparent",
                        borderBottom: "1px solid var(--border-hairline)",
                      }}
                      onMouseEnter={(e) => {
                        if (!isSelected) e.currentTarget.style.backgroundColor = "var(--bg-hover)";
                      }}
                      onMouseLeave={(e) => {
                        if (!isSelected) e.currentTarget.style.backgroundColor = "transparent";
                      }}
                    >
                      {r.getVisibleCells().map((cell) => (
                        <td key={cell.id} className="px-4 py-3 align-top">
                          {flexRender(cell.column.columnDef.cell, cell.getContext())}
                        </td>
                      ))}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}
