import { useEffect } from "react";
import {
  X,
  ExternalLink,
  FileCheck2,
  FileText,
  AlertCircle,
  MessageSquareText,
  Clock,
  ShieldCheck,
  Calendar,
  MapPin,
  Mail,
} from "lucide-react";
import type { ApplicationRow } from "../types";
import type { CopyDict } from "../i18n";
import { StatusBadge } from "./StatusBadge";

interface DetailDrawerProps {
  row: ApplicationRow | null;
  t: CopyDict;
  onClose: () => void;
}

export function DetailDrawer({ row, t, onClose }: DetailDrawerProps) {
  useEffect(() => {
    if (!row) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [row, onClose]);

  if (!row) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end"
      role="dialog"
      aria-modal="true"
      aria-label={row.company}
    >
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/45"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Slide-over panel */}
      <aside
        className="relative z-10 w-full max-w-2xl h-full overflow-y-auto flex flex-col"
        style={{
          backgroundColor: "var(--bg-surface)",
          borderInlineStart: "1px solid var(--border-strong)",
        }}
      >
        {/* Sticky header */}
        <div
          className="sticky top-0 z-10 px-5 py-4 flex items-start justify-between gap-3"
          style={{
            backgroundColor: "var(--bg-surface)",
            borderBottom: "1px solid var(--border-hairline)",
          }}
        >
          <div className="min-w-0 flex flex-col gap-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge status={row.status} t={t} size="md" />
              <span className="text-xs font-mono-data" style={{ color: "var(--ink-muted)" }}>
                #{row.row_index} | {row.channel}
              </span>
            </div>
            <h2
              className="text-lg font-semibold leading-snug break-words"
              style={{ color: "var(--ink-primary)" }}
            >
              {row.company}
            </h2>
            <p className="text-xs" style={{ color: "var(--ink-secondary)" }}>
              {row.segment}
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label={t.drawerClose}
            className="p-2 rounded-lg shrink-0 cursor-pointer transition-colors"
            style={{
              backgroundColor: "var(--bg-sunken)",
              color: "var(--ink-primary)",
              border: "1px solid var(--border-hairline)",
            }}
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Body */}
        <div className="p-5 flex flex-col gap-5">
          {/* Active alerts banner */}
          {(row.followup_due || row.ghosting_risk || row.verify_sent) && (
            <div
              className="rounded-xl p-3.5 flex flex-col gap-1.5 text-xs"
              title={row.followup_due ? t.followupRuleTooltip : undefined}
              style={{
                backgroundColor: row.followup_due
                  ? "var(--accent-vermilion-soft)"
                  : row.status === "No Reply Yet"
                  ? "var(--accent-ghost-soft)"
                  : "var(--accent-amber-soft)",
                border:
                  row.status === "No Reply Yet" && !row.followup_due
                    ? "1px solid var(--accent-ghost-border)"
                    : "1px solid var(--border-hairline)",
                color: row.followup_due
                  ? "var(--accent-vermilion)"
                  : row.status === "No Reply Yet"
                  ? "var(--accent-ghost)"
                  : "var(--accent-amber)",
              }}
            >
              <div className="font-semibold flex items-center gap-1.5">
                <Clock className="w-4 h-4 shrink-0" />
                <span>
                  {row.followup_due &&
                    `${t.alertFollowupTab}: ${row.business_days_since_sent ?? 0} ${t.workdaysShort} (${t.kpiFollowupSub})`}
                  {row.followup_due && row.ghosting_risk ? " | " : ""}
                  {row.ghosting_risk &&
                    `${t.statusLabels["No Reply Yet"]}: ${row.days_since_sent ?? 0}${t.sentDaysAgo}`}
                </span>
              </div>
              {row.verify_sent && <div>{t.verifyEmailHint}</div>}
            </div>
          )}

          {/* Role / Angle + Portal link */}
          <div className="flex flex-col gap-2">
            <p
              className="text-sm leading-relaxed"
              style={{ color: "var(--ink-primary)" }}
            >
              {row.angle}
            </p>
            {row.portal_url && (
              <div>
                <a
                  href={row.portal_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold"
                  style={{
                    backgroundColor: "var(--accent-teal)",
                    color: "#fcfaf5",
                  }}
                >
                  <ExternalLink className="w-3.5 h-3.5" />
                  <span>{t.drawerOpenPortal}</span>
                </a>
              </div>
            )}
          </div>

          {/* Key Metadata Grid */}
          <div
            className="rounded-xl p-4 grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs"
            style={{
              backgroundColor: "var(--bg-sunken)",
              border: "1px solid var(--border-hairline)",
            }}
          >
            <div className="flex items-start gap-2">
              <Mail className="w-4 h-4 shrink-0 mt-0.5" style={{ color: "var(--ink-muted)" }} />
              <div className="min-w-0">
                <div style={{ color: "var(--ink-muted)" }}>{t.drawerContact}</div>
                <div className="font-medium break-words" style={{ color: "var(--ink-primary)" }}>
                  {row.contact_name}
                </div>
                <div
                  className="font-mono-data break-all mt-0.5"
                  style={{ color: "var(--ink-secondary)" }}
                >
                  {row.email}
                </div>
              </div>
            </div>

            <div className="flex items-start gap-2">
              <MapPin className="w-4 h-4 shrink-0 mt-0.5" style={{ color: "var(--ink-muted)" }} />
              <div className="min-w-0">
                <div style={{ color: "var(--ink-muted)" }}>{t.drawerLocation}</div>
                <div className="font-medium" style={{ color: "var(--ink-primary)" }}>
                  {row.raw_city}
                </div>
                <div className="mt-0.5" style={{ color: "var(--ink-secondary)" }}>
                  {t.regionLabels[row.region_bucket] || row.region_bucket}
                </div>
              </div>
            </div>

            <div className="flex items-start gap-2">
              <Calendar className="w-4 h-4 shrink-0 mt-0.5" style={{ color: "var(--ink-muted)" }} />
              <div className="min-w-0">
                <div style={{ color: "var(--ink-muted)" }}>{t.drawerDates}</div>
                <div className="font-mono-data" style={{ color: "var(--ink-primary)" }}>
                  {t.drawerSentOn}: {row.date_sent}
                  {row.days_since_sent !== null && (
                    <span style={{ color: "var(--ink-muted)" }}>
                      {" "}
                      ({row.days_since_sent}d / {row.business_days_since_sent ?? 0} {t.workdaysShort})
                    </span>
                  )}
                </div>
                <div className="font-mono-data mt-0.5" style={{ color: "var(--ink-secondary)" }}>
                  {t.drawerFollowupOn}: {row.followup_date || "-"}
                  {!row.followup_eligible && (
                    <span className="ms-1 font-sans text-[11px]" style={{ color: "var(--ink-muted)" }}>
                      ({t.followupNotEligible})
                    </span>
                  )}
                </div>
              </div>
            </div>

            <div className="flex items-start gap-2">
              <ShieldCheck className="w-4 h-4 shrink-0 mt-0.5" style={{ color: "var(--ink-muted)" }} />
              <div className="min-w-0">
                <div style={{ color: "var(--ink-muted)" }}>{t.drawerRawStatus}</div>
                <div className="font-medium break-words" style={{ color: "var(--ink-primary)" }}>
                  {row.raw_status}
                </div>
              </div>
            </div>
          </div>

          {/* Resume / CV Sent */}
          <div className="surface-panel rounded-xl p-4 flex flex-col gap-2.5">
            <div className="flex items-center justify-between gap-2">
              <h3
                className="text-xs font-semibold flex items-center gap-1.5"
                style={{ color: "var(--ink-primary)" }}
              >
                <FileCheck2 className="w-4 h-4" style={{ color: "var(--accent-teal)" }} />
                <span>{t.drawerCvSection}</span>
              </h3>
              {row.cv_meta && (
                <span
                  className="text-[11px] font-semibold px-2 py-0.5 rounded-full"
                  style={{
                    backgroundColor: row.cv_meta.is_active
                      ? "var(--accent-teal-soft)"
                      : "var(--accent-slate-soft)",
                    color: row.cv_meta.is_active ? "var(--accent-teal)" : "var(--accent-slate)",
                  }}
                >
                  {row.cv_meta.is_active ? t.drawerCvActive : t.drawerCvArchived}
                </span>
              )}
            </div>

            <div className="font-mono-data text-xs font-semibold break-all" style={{ color: "var(--ink-primary)" }}>
              {row.cv_id || "-"}
            </div>

            {row.cv_meta && (
              <div className="text-xs flex flex-col gap-1.5" style={{ color: "var(--ink-secondary)" }}>
                {row.cv_meta.track_audience && <div>{row.cv_meta.track_audience}</div>}
                {row.cv_meta.external_filename && (
                  <div className="font-mono-data text-[11px]">
                    {t.drawerSendFilename}: {row.cv_meta.external_filename}
                  </div>
                )}
                {(row.cv_meta.sha256_short || row.cv_meta.full_sha256) && (
                  <details className="text-[11px]" style={{ color: "var(--ink-muted)" }}>
                    <summary className="cursor-pointer select-none font-medium">
                      {t.drawerTechnicalDetails}
                    </summary>
                    <div className="font-mono-data text-[10px] break-all mt-1">
                      {t.drawerSha}: {row.cv_meta.full_sha256 || row.cv_meta.sha256_short}
                    </div>
                  </details>
                )}

                {row.cv_meta.interview_guidance && (
                  <div
                    className="mt-1 rounded-lg p-3 text-xs leading-relaxed"
                    style={{
                      backgroundColor: "var(--accent-amber-soft)",
                      color: "var(--ink-primary)",
                      border: "1px solid var(--border-hairline)",
                    }}
                  >
                    <div
                      className="font-semibold flex items-center gap-1.5 mb-1"
                      style={{ color: "var(--accent-amber)" }}
                    >
                      <AlertCircle className="w-3.5 h-3.5" />
                      <span>{t.drawerInterviewGuide}</span>
                    </div>
                    <p className="m-0">{row.cv_meta.interview_guidance}</p>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Cover Letter Card */}
          <div className="surface-panel rounded-xl p-4 flex flex-col gap-2">
            <h3
              className="text-xs font-semibold flex items-center gap-1.5"
              style={{ color: "var(--ink-primary)" }}
            >
              <FileText className="w-4 h-4" style={{ color: "var(--accent-teal)" }} />
              <span>{t.drawerClSection}</span>
            </h3>
            {!row.cl_meta ? (
              <p className="text-xs m-0" style={{ color: "var(--ink-muted)" }}>
                {row.answers_entry?.cover_letter || t.drawerClNone}
              </p>
            ) : (
              <div className="text-xs flex flex-col gap-1.5">
                <div
                  className="font-mono-data font-semibold break-all"
                  style={{ color: "var(--ink-primary)" }}
                >
                  {row.cl_meta.cl_id}
                </div>
                <div style={{ color: "var(--ink-secondary)" }}>{row.cl_meta.status}</div>
                {row.cl_meta.registry_indexed ? (
                  <div className="flex flex-col gap-1 text-[11px]" style={{ color: "var(--ink-muted)" }}>
                    {row.cl_meta.external_filename && (
                      <span className="font-mono-data">
                        {t.drawerSendFilename}: {row.cl_meta.external_filename}
                      </span>
                    )}
                    {(row.cl_meta.sha256_short || row.cl_meta.full_sha256) && (
                      <details>
                        <summary className="cursor-pointer select-none font-medium">
                          {t.drawerTechnicalDetails}
                        </summary>
                        <div className="font-mono-data text-[10px] break-all mt-1">
                          {t.drawerSha}: {row.cl_meta.full_sha256 || row.cl_meta.sha256_short}
                        </div>
                      </details>
                    )}
                  </div>
                ) : (
                  <p className="text-[11px] m-0" style={{ color: "var(--ink-muted)" }}>
                    {t.drawerClUnindexed}
                  </p>
                )}
              </div>
            )}
          </div>

          {/* Notes */}
          {row.notes_items.length > 0 && (
            <div className="surface-panel rounded-xl p-4 flex flex-col gap-2">
              <h3 className="text-xs font-semibold" style={{ color: "var(--ink-primary)" }}>
                {t.drawerNotesSection}
              </h3>
              <ul className="m-0 ps-4 flex flex-col gap-1.5 text-xs leading-relaxed">
                {row.notes_items.map((note, idx) => (
                  <li key={idx} style={{ color: "var(--ink-secondary)" }}>
                    {note}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Saved Form Answers */}
          <div className="surface-panel rounded-xl p-4 flex flex-col gap-3">
            <div className="flex items-center justify-between gap-2">
              <h3
                className="text-xs font-semibold flex items-center gap-1.5"
                style={{ color: "var(--ink-primary)" }}
              >
                <MessageSquareText className="w-4 h-4" style={{ color: "var(--accent-teal)" }} />
                <span>{t.drawerQaSection}</span>
              </h3>
              {row.answers_entry && (
                <span className="text-xs font-mono-data" style={{ color: "var(--ink-muted)" }}>
                  {row.answers_entry.qa_pairs.length} Q&A
                </span>
              )}
            </div>

            {!row.answers_entry ? (
              <p className="text-xs m-0" style={{ color: "var(--ink-muted)" }}>
                {t.drawerNoQa}
              </p>
            ) : (
              <div className="flex flex-col gap-3">
                {row.answers_entry.why_applied && (
                  <div
                    className="rounded-lg p-3 text-xs leading-relaxed"
                    style={{
                      backgroundColor: "var(--bg-sunken)",
                      border: "1px solid var(--border-hairline)",
                    }}
                  >
                    <div className="font-semibold mb-1" style={{ color: "var(--ink-primary)" }}>
                      {t.drawerWhyApplied}
                    </div>
                    <p className="m-0" style={{ color: "var(--ink-secondary)" }}>
                      {row.answers_entry.why_applied}
                    </p>
                  </div>
                )}

                {row.answers_entry.additional_docs && (
                  <div className="text-xs">
                    <span className="font-semibold" style={{ color: "var(--ink-primary)" }}>
                      {t.drawerExtraDocs}:{" "}
                    </span>
                    <span className="font-mono-data" style={{ color: "var(--ink-secondary)" }}>
                      {row.answers_entry.additional_docs}
                    </span>
                  </div>
                )}

                <div className="flex flex-col gap-2">
                  {row.answers_entry.qa_pairs.map((qa, idx) => (
                    <div
                      key={idx}
                      className="rounded-lg p-3 text-xs flex flex-col gap-1"
                      style={{
                        backgroundColor: "var(--bg-sunken)",
                        border: "1px solid var(--border-hairline)",
                      }}
                    >
                      <div className="font-medium" style={{ color: "var(--ink-secondary)" }}>
                        {qa.question}
                      </div>
                      <div
                        className="font-semibold leading-relaxed"
                        style={{ color: "var(--ink-primary)" }}
                      >
                        {qa.answer}
                      </div>
                      {qa.note && (
                        <div className="text-[11px]" style={{ color: "var(--ink-muted)" }}>
                          ({qa.note})
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </aside>
    </div>
  );
}
