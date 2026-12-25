import { useCallback, useEffect, useRef, useState } from "react";
import { RefreshCw, Tv, Sun, Moon, Languages, Shield } from "lucide-react";
import type { AlertFilter, ApplicationRow, DashboardData, Lang } from "./types";
import { COPY } from "./i18n";
import { KpiStrip } from "./components/KpiStrip";
import { ActionAlerts } from "./components/ActionAlerts";
import { ChartsGrid } from "./components/ChartsGrid";
import { ApplicationsTable } from "./components/ApplicationsTable";
import { DetailDrawer } from "./components/DetailDrawer";
import { TvOverview } from "./components/TvOverview";

const POLL_INTERVAL_MS = 15_000;

const TV_UA_REGEX =
  /SmartTV|SMART-TV|Tizen|Web0S|WebOS|GoogleTV|Android TV|BRAVIA|VIDAA|HbbTV|NetCast|Viera|AFT[A-Z0-9]|Silk|Xbox|PlayStation|\bTV\b/i;

function detectInitialTvMode(): boolean {
  if (typeof window === "undefined") return false;
  const param = new URLSearchParams(window.location.search).get("tv");
  if (param === "1") return true;
  if (param === "0") return false;
  try {
    const saved = localStorage.getItem("career-tracker-tv");
    if (saved === "1") return true;
    if (saved === "0") return false;
  } catch {
    // ignore restricted storage
  }
  return TV_UA_REGEX.test(navigator.userAgent || "");
}

export default function App() {
  const initialTv = detectInitialTvMode();

  const [lang, setLang] = useState<Lang>(() => {
    const saved = localStorage.getItem("career-tracker-lang");
    return saved === "ar" ? "ar" : "en";
  });

  const [darkMode, setDarkMode] = useState<boolean>(() => {
    if (initialTv) return true;
    const saved = localStorage.getItem("career-tracker-theme");
    return saved === "dark";
  });

  const [tvMode, setTvMode] = useState<boolean>(initialTv);

  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [regionFilter, setRegionFilter] = useState("all");
  const [trackFilter, setTrackFilter] = useState("all");
  const [alertFilter, setAlertFilter] = useState<AlertFilter>("all");
  const [selectedRowKey, setSelectedRowKey] = useState<string | null>(null);

  const ledgerRef = useRef<HTMLDivElement | null>(null);
  const t = COPY[lang];

  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    document.title = t.appTitle;
    localStorage.setItem("career-tracker-lang", lang);
  }, [lang, t.appTitle]);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", darkMode);
    localStorage.setItem("career-tracker-theme", darkMode ? "dark" : "light");
  }, [darkMode]);

  const fetchDashboard = useCallback(async (isManual = false) => {
    if (isManual) setRefreshing(true);
    try {
      const res = await fetch("/api/dashboard", { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json: DashboardData = await res.json();
      setData(json);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Network error");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboard(false);
    const id = window.setInterval(() => {
      fetchDashboard(false);
    }, POLL_INTERVAL_MS);
    return () => window.clearInterval(id);
  }, [fetchDashboard]);

  const resetFilters = () => {
    setSearch("");
    setStatusFilter("all");
    setRegionFilter("all");
    setTrackFilter("all");
    setAlertFilter("all");
  };

  const scrollToLedger = () => {
    ledgerRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  const selectedRow: ApplicationRow | null =
    data && selectedRowKey
      ? data.applications.find((a) => a.row_key === selectedRowKey) ?? null
      : null;

  const toggleTvMode = () => {
    setTvMode((prev) => {
      const next = !prev;
      try {
        localStorage.setItem("career-tracker-tv", next ? "1" : "0");
      } catch {
        // ignore restricted storage
      }
      if (next) setDarkMode(true);
      return next;
    });
  };

  return (
    <div className="min-h-screen flex flex-col">
      {/* Top Command Bar */}
      <header
        className="sticky top-0 z-30"
        style={{
          backgroundColor: "var(--bg-canvas)",
          borderBottom: "1px solid var(--border-hairline)",
        }}
      >
        <div
          className={`mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-3 ${
            tvMode ? "max-w-[1880px]" : "max-w-[1440px]"
          }`}
        >
          <div className="min-w-0 flex flex-col gap-0.5">
            <div className="flex items-center gap-2.5">
              <h1
                className={`font-semibold tracking-tight leading-tight ${
                  tvMode ? "text-2xl sm:text-3xl" : "text-lg sm:text-xl"
                }`}
                style={{ color: "var(--ink-primary)" }}
              >
                {t.appTitle}
              </h1>
              <span
                className="hidden sm:inline-flex items-center gap-1 text-[11px] font-medium px-2 py-0.5 rounded-full"
                style={{
                  backgroundColor: "var(--accent-teal-soft)",
                  color: "var(--accent-teal)",
                }}
              >
                <Shield className="w-3 h-3" />
                {t.localPrivateBadge}
              </span>
            </div>
            {!tvMode && (
              <p className="text-xs truncate max-w-xl" style={{ color: "var(--ink-muted)" }}>
                {t.appSubtitle}
              </p>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {/* Sync status */}
            {data && (
              <div
                className="hidden sm:flex items-center gap-2 px-2.5 py-1.5 rounded-lg text-xs font-mono-data"
                style={{
                  backgroundColor: "var(--bg-surface)",
                  border: "1px solid var(--border-hairline)",
                  color: "var(--ink-secondary)",
                }}
                title={`${t.syncedLabel}: ${data.generated_at} ${data.timezone}`}
              >
                <span
                  className="w-2 h-2 rounded-full shrink-0"
                  style={{ backgroundColor: "var(--accent-teal)" }}
                />
                <span>
                  {data.generated_at.split(" ")[1] || data.generated_at} {data.timezone}
                </span>
                <span style={{ color: "var(--ink-muted)" }}>| {t.autoRefreshLabel}</span>
              </div>
            )}

            {/* Manual Refresh */}
            <button
              type="button"
              onClick={() => fetchDashboard(true)}
              disabled={refreshing}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium cursor-pointer transition-colors"
              style={{
                backgroundColor: "var(--bg-surface)",
                color: "var(--ink-primary)",
                border: "1px solid var(--border-hairline)",
              }}
            >
              <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? "animate-spin" : ""}`} />
              <span className="hidden sm:inline">{refreshing ? t.refreshing : t.refreshNow}</span>
            </button>

            {/* EN / AR toggle */}
            <button
              type="button"
              onClick={() => setLang((prev) => (prev === "en" ? "ar" : "en"))}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold cursor-pointer transition-colors"
              style={{
                backgroundColor: "var(--bg-surface)",
                color: "var(--ink-primary)",
                border: "1px solid var(--border-hairline)",
              }}
              aria-label="Toggle language"
            >
              <Languages className="w-3.5 h-3.5" />
              <span>{lang === "en" ? "العربية" : "EN"}</span>
            </button>

            {/* Paper / Dark toggle */}
            <button
              type="button"
              onClick={() => setDarkMode((prev) => !prev)}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium cursor-pointer transition-colors"
              style={{
                backgroundColor: "var(--bg-surface)",
                color: "var(--ink-primary)",
                border: "1px solid var(--border-hairline)",
              }}
              aria-label="Toggle color theme"
            >
              {darkMode ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
              <span className="hidden sm:inline">{darkMode ? t.lightMode : t.darkMode}</span>
            </button>

            {/* TV Mode toggle */}
            <button
              type="button"
              onClick={toggleTvMode}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer transition-colors"
              style={{
                backgroundColor: tvMode ? "var(--accent-teal)" : "var(--ink-primary)",
                color: tvMode ? "#fcfaf5" : "var(--bg-canvas)",
              }}
            >
              <Tv className="w-3.5 h-3.5" />
              <span>{tvMode ? t.exitTvMode : t.tvMode}</span>
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main
        className={`w-full mx-auto px-4 sm:px-6 py-5 flex-1 flex flex-col gap-5 ${
          tvMode ? "max-w-[1880px]" : "max-w-[1440px]"
        }`}
      >
        {data?.demo_mode && (
          <div
            className="rounded-xl px-4 py-2.5 text-xs font-medium"
            style={{
              backgroundColor: "var(--accent-amber-soft)",
              color: "var(--accent-amber)",
              border: "1px solid var(--border-hairline)",
            }}
          >
            {t.demoBanner}
          </div>
        )}

        {loading && !data ? (
          <div className="flex flex-col gap-4">
            <div className="surface-panel rounded-xl h-24 animate-pulse" />
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <div className="surface-panel rounded-xl h-64 animate-pulse" />
              <div className="surface-panel rounded-xl h-64 animate-pulse" />
            </div>
            <div className="surface-panel rounded-xl h-96 animate-pulse" />
          </div>
        ) : error && !data ? (
          <div className="surface-panel rounded-xl p-8 text-center flex flex-col items-center gap-3">
            <h2 className="text-base font-semibold" style={{ color: "var(--accent-vermilion)" }}>
              {t.errorLoadTitle}
            </h2>
            <p className="text-xs max-w-md" style={{ color: "var(--ink-secondary)" }}>
              {t.errorLoadBody}
            </p>
            <button
              type="button"
              onClick={() => fetchDashboard(true)}
              className="px-4 py-2 rounded-lg text-xs font-semibold cursor-pointer"
              style={{
                backgroundColor: "var(--ink-primary)",
                color: "var(--bg-canvas)",
              }}
            >
              {t.retry}
            </button>
          </div>
        ) : data ? (
          tvMode ? (
            <TvOverview
              data={data}
              t={t}
              darkMode={darkMode}
              onSelectRow={(row) => setSelectedRowKey(row.row_key)}
            />
          ) : (
            <>
              {/* Mobile live sync caption */}
              <div
                className="sm:hidden flex items-center justify-between text-xs font-mono-data px-1"
                style={{ color: "var(--ink-muted)" }}
              >
                <span>
                  {t.syncedLabel}: {data.generated_at} {data.timezone}
                </span>
                <span>{t.autoRefreshLabel}</span>
              </div>

              <KpiStrip
                kpis={data.kpis}
                t={t}
                activeAlertFilter={alertFilter}
                statusFilter={statusFilter}
                onSelectTotal={() => {
                  resetFilters();
                  scrollToLedger();
                }}
                onSelectActive={() => {
                  setAlertFilter("all");
                  setStatusFilter((prev) => (prev === "active" ? "all" : "active"));
                  scrollToLedger();
                }}
                onSelectUnderReview={() => {
                  setAlertFilter("all");
                  setStatusFilter((prev) => (prev === "in_motion" ? "all" : "in_motion"));
                  scrollToLedger();
                }}
                onSelectRejected={() => {
                  setAlertFilter("all");
                  setStatusFilter((prev) => (prev === "Rejected" ? "all" : "Rejected"));
                  scrollToLedger();
                }}
                onSelectAlert={(filter) => {
                  setStatusFilter("all");
                  setAlertFilter(filter);
                  scrollToLedger();
                }}
              />

              <ActionAlerts
                alerts={data.alerts}
                t={t}
                onOpenRow={(rowKey) => setSelectedRowKey(rowKey)}
                onFilterAlert={(filter) => {
                  setStatusFilter("all");
                  setAlertFilter(filter);
                  scrollToLedger();
                }}
              />

              <ChartsGrid
                data={data}
                t={t}
                darkMode={darkMode}
                onSelectStatus={(st) => {
                  setStatusFilter((prev) => (prev === st ? "all" : st));
                  scrollToLedger();
                }}
                onSelectRegion={(reg) => {
                  setRegionFilter((prev) => (prev === reg ? "all" : reg));
                  scrollToLedger();
                }}
                onSelectTrack={(tr) => {
                  setTrackFilter((prev) => (prev === tr ? "all" : tr));
                  scrollToLedger();
                }}
              />

              <div ref={ledgerRef}>
                <ApplicationsTable
                  applications={data.applications}
                  t={t}
                  search={search}
                  onSearchChange={setSearch}
                  statusFilter={statusFilter}
                  onStatusFilterChange={setStatusFilter}
                  regionFilter={regionFilter}
                  onRegionFilterChange={setRegionFilter}
                  trackFilter={trackFilter}
                  onTrackFilterChange={setTrackFilter}
                  alertFilter={alertFilter}
                  onAlertFilterChange={setAlertFilter}
                  onResetFilters={resetFilters}
                  onSelectRow={(row) => setSelectedRowKey(row.row_key)}
                  selectedRowKey={selectedRowKey}
                />
              </div>
            </>
          )
        ) : null}
      </main>

      <DetailDrawer
        row={selectedRow}
        t={t}
        onClose={() => setSelectedRowKey(null)}
      />
    </div>
  );
}
