"""Zero-dependency parser for Career Tracker data files.

Reads structured data from a local data directory:
  - tracker.csv (primary application ledger)
  - application-details.jsonl (optional per-application form Q&As and notes)
  - learned-answers.json (optional reusable Q&A bank)
  - cvs/manifest.json (optional resume & cover letter metadata)
  - human-review-queue.json (optional items awaiting user review)
  - preferences.json (optional timezone / workweek / threshold overrides)

100% Python 3.10+ standard library — zero third-party imports.
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None  # type: ignore[assignment]

CANONICAL_CSV_HEADERS = [
    "Company",
    "Contact",
    "Email",
    "Channel",
    "City",
    "Segment",
    "CV ID",
    "CV Track",
    "Cover Letter ID",
    "Date Sent",
    "Role / Angle",
    "Status",
    "Follow-up Date",
    "Notes",
]

FUNNEL_STAGES = [
    "Submitted",
    "Under Consideration",
    "Calls",
    "Screening",
    "No Reply After Screen",
    "Interview",
    "Offer",
    "Scheduled",
    "No Reply Yet",
    "Rejected",
    "Bounced",
    "Skipped",
]

DAY_NAME_MAP = {
    "mon": 0, "monday": 0,
    "tue": 1, "tuesday": 1,
    "wed": 2, "wednesday": 2,
    "thu": 3, "thursday": 3,
    "fri": 4, "friday": 4,
    "sat": 5, "saturday": 5,
    "sun": 6, "sunday": 6,
}

DEFAULT_WEEKEND_DAYS = frozenset({5, 6})  # Saturday, Sunday
DEFAULT_GHOST_DAYS = 14
DEFAULT_FOLLOWUP_WORKDAYS = 7

_CACHE: dict[tuple[Any, ...], tuple[dict[str, int], dict[str, Any]]] = {}


def parse_weekend_spec(spec: str | list[Any] | set[int] | frozenset[int] | None) -> frozenset[int]:
    """Parse weekend specification like 'fri,sat' or [4, 5] into weekday ints (Mon=0..Sun=6)."""
    if spec is None:
        return DEFAULT_WEEKEND_DAYS
    if isinstance(spec, (set, frozenset)):
        days = {int(d) for d in spec if 0 <= int(d) <= 6}
        return frozenset(days) if days else DEFAULT_WEEKEND_DAYS
    tokens = [t.strip().lower() for t in (spec.split(",") if isinstance(spec, str) else [str(x) for x in spec])]
    days: set[int] = set()
    for tok in tokens:
        if not tok:
            continue
        if tok.isdigit() and 0 <= int(tok) <= 6:
            days.add(int(tok))
        elif tok in DAY_NAME_MAP:
            days.add(DAY_NAME_MAP[tok])
    return frozenset(days) if days else DEFAULT_WEEKEND_DAYS


def get_now(tz_name: str | None = None) -> tuple[datetime, str]:
    """Return timezone-aware current datetime and display timezone label with safe fallback."""
    if tz_name and ZoneInfo is not None:
        try:
            tz = ZoneInfo(tz_name)
            now = datetime.now(tz)
            return now, now.tzname() or tz_name
        except Exception:
            pass
    now = datetime.now().astimezone()
    return now, now.tzname() or "Local"


def parse_iso_date(val: str | None) -> date | None:
    if not val:
        return None
    text = val.strip()
    if not text or text in {"-", "—", "n/a", "N/A", "TBD"}:
        return None
    m = re.search(r"(\d{4}-\d{2}-\d{2})", text)
    if not m:
        return None
    try:
        return date.fromisoformat(m.group(1))
    except ValueError:
        return None


def count_business_days(start: date, end: date, weekend_days: frozenset[int]) -> int:
    """Count workdays elapsed strictly after `start` up to and including `end`."""
    if end <= start:
        return 0
    total_days = (end - start).days
    full_weeks, rem = divmod(total_days, 7)
    workdays_per_week = 7 - len(weekend_days)
    count = full_weeks * workdays_per_week
    cur = start + timedelta(days=full_weeks * 7 + 1)
    for _ in range(rem):
        if cur.weekday() not in weekend_days:
            count += 1
        cur += timedelta(days=1)
    return count


def normalize_status(raw: str, days_since_sent: int | None, ghost_days: int) -> str:
    """Normalize arbitrary status text into canonical tracker stages."""
    s = (raw or "").strip()
    low = s.lower()
    if not low or low in {"-", "—"}:
        return "No Reply Yet" if (days_since_sent is not None and days_since_sent >= ghost_days) else "Submitted"
    if "offer" in low:
        return "Offer"
    if "reject" in low or "declin" in low or "not selected" in low or "unsuccessful" in low:
        return "Rejected"
    if "bounc" in low or "undeliver" in low:
        return "Bounced"
    if "skip" in low or "withdr" in low:
        return "Skipped"
    if ("screen" in low or "call" in low) and ("ghost" in low or "no reply" in low or "silent" in low):
        return "No Reply After Screen"
    if "no reply after screen" in low:
        return "No Reply After Screen"
    if "interview" in low or "technical" in low or "onsite" in low or "panel" in low:
        return "Interview"
    if "screen" in low or "assessment" in low or "take-home" in low:
        return "Screening"
    if "call" in low or "phone" in low or "recruiter" in low:
        return "Calls"
    if "under consideration" in low or "in review" in low or "reviewing" in low or "shortlist" in low:
        return "Under Consideration"
    if "schedul" in low or "queued" in low or "draft" in low:
        return "Scheduled"
    if "ghost" in low or "no reply" in low or "no response" in low or "silent" in low:
        return "No Reply Yet"
    if "submit" in low or "applied" in low or "sent" in low:
        if days_since_sent is not None and days_since_sent >= ghost_days:
            return "No Reply Yet"
        return "Submitted"
    return s


def classify_location(raw_city: str) -> tuple[str, str]:
    """Return (group_bucket, display_city) dynamically with zero hardcoded geography."""
    text = (raw_city or "").strip()
    if not text or text in {"-", "—"}:
        return "Unspecified", "Unspecified"
    low = text.lower()
    if "remote" in low:
        return "Remote", text
    if "hybrid" in low or "multi" in low or "/" in text:
        return "Hybrid", text
    primary = text.split(",")[0].strip()
    return primary or text, text


def is_direct_email(channel: str, email_field: str) -> bool:
    ch = (channel or "").strip().lower()
    em = (email_field or "").strip().lower()
    portal_markers = ("linkedin", "portal", "workday", "greenhouse", "lever", "ashby", "indeed", "form", "careers")
    if any(p in ch for p in portal_markers):
        return False
    if "email" in ch or "direct" in ch or "mail" in ch:
        return True
    return "@" in em and not em.startswith("http")


def _extract_url(text: str) -> str | None:
    m = re.search(r"https?://[^\s<>\"')]+", text or "")
    return m.group(0) if m else None


def _extract_email(text: str) -> str | None:
    m = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text or "")
    return m.group(0) if m else None


def _get_col(row: dict[str, str], *aliases: str) -> str:
    lower_map = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k is not None}
    for alias in aliases:
        val = lower_map.get(alias.lower())
        if val is not None and val != "":
            return val
    return ""


def _read_json_optional(path: Path) -> Any:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _read_jsonl_optional(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    items: list[dict[str, Any]] = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if isinstance(obj, dict):
                    items.append(obj)
            except json.JSONDecodeError:
                continue
    except OSError:
        return []
    return items


def _collect_mtimes(data_dir: Path) -> dict[str, int]:
    tracked = {
        "tracker.csv": data_dir / "tracker.csv",
        "application-details.jsonl": data_dir / "application-details.jsonl",
        "learned-answers.json": data_dir / "learned-answers.json",
        "cvs/manifest.json": data_dir / "cvs" / "manifest.json",
        "human-review-queue.json": data_dir / "human-review-queue.json",
        "preferences.json": data_dir / "preferences.json",
    }
    mtimes: dict[str, int] = {}
    for key, p in tracked.items():
        try:
            if p.is_file():
                mtimes[key] = p.stat().st_mtime_ns
        except OSError:
            pass
    return mtimes


def _build_registries(data_dir: Path) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]], list[dict[str, Any]]]:
    manifest = _read_json_optional(data_dir / "cvs" / "manifest.json")
    cv_map: dict[str, dict[str, Any]] = {}
    cl_map: dict[str, dict[str, Any]] = {}
    if isinstance(manifest, dict):
        raw_cvs = manifest.get("cvs", [])
        raw_cls = manifest.get("cover_letters", [])
    elif isinstance(manifest, list):
        raw_cvs = manifest
        raw_cls = []
    else:
        raw_cvs, raw_cls = [], []

    for item in raw_cvs:
        if not isinstance(item, dict):
            continue
        cid = str(item.get("cv_id") or item.get("id") or "").strip()
        if not cid:
            continue
        full_sha = item.get("full_sha256") or item.get("sha256")
        sha_short = item.get("sha256_short") or (str(full_sha)[:12] if full_sha else "")
        cv_map[cid] = {
            "cv_id": cid,
            "status": str(item.get("status", "Active")),
            "is_active": bool(item.get("is_active", str(item.get("status", "Active")).lower() == "active")),
            "date": str(item.get("date", "")),
            "track_audience": str(item.get("track_audience") or item.get("track") or ""),
            "external_filename": str(item.get("external_filename") or item.get("filename") or ""),
            "snapshot_path": str(item.get("snapshot_path") or item.get("path") or ""),
            "sha256_short": sha_short,
            "full_sha256": str(full_sha) if full_sha else None,
            "interview_guidance": item.get("interview_guidance"),
            "profile_notes": list(item.get("profile_notes", [])),
        }

    for item in raw_cls:
        if not isinstance(item, dict):
            continue
        clid = str(item.get("cl_id") or item.get("id") or "").strip()
        if not clid:
            continue
        full_sha = item.get("full_sha256") or item.get("sha256")
        cl_map[clid] = {
            "cl_id": clid,
            "registry_bucket": str(item.get("registry_bucket", "Active")),
            "status": str(item.get("status", "Sent")),
            "date": str(item.get("date", "")),
            "target": str(item.get("target", "")),
            "paired_cv_id": str(item.get("paired_cv_id", "")),
            "external_filename": item.get("external_filename"),
            "path": item.get("path"),
            "sha256_short": item.get("sha256_short") or (str(full_sha)[:12] if full_sha else None),
            "full_sha256": str(full_sha) if full_sha else None,
            "registry_indexed": True,
            "notes": list(item.get("notes", [])),
        }

    learned = _read_json_optional(data_dir / "learned-answers.json")
    learned_list: list[dict[str, Any]] = []
    if isinstance(learned, list):
        learned_list = [x for x in learned if isinstance(x, dict)]
    elif isinstance(learned, dict):
        raw_items = learned.get("answers") or learned.get("items")
        if isinstance(raw_items, list):
            learned_list = [x for x in raw_items if isinstance(x, dict)]
        else:
            learned_list = [{"question": str(k), "answer": str(v)} for k, v in learned.items()]
    return cv_map, cl_map, learned_list


def _index_details(entries: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    idx: dict[tuple[str, str], dict[str, Any]] = {}
    for raw in entries:
        company = str(raw.get("company") or "").strip().lower()
        dt = str(raw.get("date_sent") or raw.get("date") or "").strip()
        qa_pairs = []
        for pair in raw.get("qa_pairs") or raw.get("answers") or []:
            if isinstance(pair, dict):
                qa_pairs.append({
                    "question": str(pair.get("question") or pair.get("q") or ""),
                    "answer": str(pair.get("answer") or pair.get("a") or ""),
                    "note": pair.get("note"),
                })
        normalized = {
            "date": dt,
            "heading": str(raw.get("heading") or raw.get("company") or ""),
            "portal_raw": str(raw.get("portal_raw") or raw.get("portal_url") or ""),
            "portal_url": raw.get("portal_url") or _extract_url(str(raw.get("portal_raw") or "")),
            "status": str(raw.get("status") or ""),
            "cv_sent": str(raw.get("cv_sent") or raw.get("cv_id") or ""),
            "cv_id": raw.get("cv_id"),
            "cover_letter": str(raw.get("cover_letter") or ""),
            "additional_docs": str(raw.get("additional_docs") or ""),
            "contact_submitted": str(raw.get("contact_submitted") or ""),
            "why_applied": str(raw.get("why_applied") or ""),
            "qa_pairs": qa_pairs,
        }
        if company:
            idx[(company, dt)] = normalized
            idx.setdefault((company, ""), normalized)
    return idx


def parse_dashboard_data(
    data_dir: str | Path,
    *,
    weekend_days: frozenset[int] | None = None,
    tz_name: str | None = None,
    today_override: date | None = None,
    demo_mode: bool = False,
) -> dict[str, Any]:
    """Parse career tracker files into the dashboard JSON payload with mtime_ns caching."""
    root = Path(data_dir).resolve()
    mtimes = _collect_mtimes(root)

    prefs = _read_json_optional(root / "preferences.json")
    prefs_dict = prefs if isinstance(prefs, dict) else {}
    eff_weekend = parse_weekend_spec(
        weekend_days if weekend_days is not None else prefs_dict.get("weekend_days")
    )
    eff_tz = tz_name or (str(prefs_dict["timezone"]) if prefs_dict.get("timezone") else None)
    ghost_days = int(prefs_dict.get("ghost_days", DEFAULT_GHOST_DAYS))
    followup_workdays = int(prefs_dict.get("followup_workdays", DEFAULT_FOLLOWUP_WORKDAYS))

    now_dt, tz_label = get_now(eff_tz)
    today = today_override or now_dt.date()

    cache_key = (str(root), tuple(sorted(eff_weekend)), eff_tz or "", today.isoformat(), demo_mode)
    cached = _CACHE.get(cache_key)
    if cached is not None and cached[0] == mtimes:
        return cached[1]

    cv_map, cl_map, learned_answers = _build_registries(root)
    details_idx = _index_details(_read_jsonl_optional(root / "application-details.jsonl"))

    review_raw = _read_json_optional(root / "human-review-queue.json")
    if isinstance(review_raw, dict):
        review_items = [x for x in (review_raw.get("items") or []) if isinstance(x, dict)]
    elif isinstance(review_raw, list):
        review_items = [x for x in review_raw if isinstance(x, dict)]
    else:
        review_items = []

    tracker_path = root / "tracker.csv"
    applications: list[dict[str, Any]] = []
    if tracker_path.is_file():
        with tracker_path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh)
            for idx, row in enumerate(reader, start=1):
                company = _get_col(row, "Company", "Organization", "Employer")
                if not company:
                    continue
                contact_name = _get_col(row, "Contact", "Contact / Recruiter", "Recruiter") or "-"
                email_field = _get_col(row, "Email", "Email / Portal", "Portal", "Link")
                channel = _get_col(row, "Channel", "Source", "Platform") or "Direct"
                raw_city = _get_col(row, "City", "City / Location", "Location") or "Unspecified"
                segment = _get_col(row, "Segment", "Industry / Segment", "Industry", "Department") or "-"
                cv_id = _get_col(row, "CV ID", "CV Version", "Resume ID", "Resume") or "-"
                cv_track = _get_col(row, "CV Track", "Track", "Role Track") or "General"
                cover_letter_id = _get_col(row, "Cover Letter ID", "Cover Letter", "CL ID") or "-"
                date_sent_str = _get_col(row, "Date Sent", "Applied Date", "Date")
                angle = _get_col(row, "Role / Angle", "Role", "Title", "Angle", "Position") or "-"
                raw_status = _get_col(row, "Status", "Stage") or "Submitted"
                followup_str = _get_col(row, "Follow-up Date", "Followup Date", "Follow-up")
                notes = _get_col(row, "Notes", "Comments")

                sent_date = parse_iso_date(date_sent_str)
                followup_date = parse_iso_date(followup_str)
                days_since = (today - sent_date).days if sent_date else None
                bdays_since = count_business_days(sent_date, today, eff_weekend) if sent_date else None
                days_overdue = (today - followup_date).days if followup_date else None

                status = normalize_status(raw_status, days_since, ghost_days)
                region_bucket, sub_city = classify_location(raw_city)
                eligible = is_direct_email(channel, email_field) and status in {"Submitted", "Scheduled"}
                followup_due = bool(
                    eligible
                    and (
                        (bdays_since is not None and bdays_since >= followup_workdays and (days_since is None or days_since < ghost_days))
                        or (days_overdue is not None and days_overdue >= 0 and (days_since is None or days_since < ghost_days))
                    )
                )
                ghosting_risk = status == "No Reply Yet"
                verify_sent = status == "Scheduled" and sent_date is not None and sent_date <= today

                details = details_idx.get((company.lower(), date_sent_str)) or details_idx.get((company.lower(), ""))
                portal_url = _extract_url(email_field) or (details.get("portal_url") if details else None)
                contact_email = _extract_email(email_field)

                cv_meta = cv_map.get(cv_id) if cv_id and cv_id != "-" else None
                cl_meta = cl_map.get(cover_letter_id) if cover_letter_id and cover_letter_id != "-" else None
                if not cl_meta and cover_letter_id and cover_letter_id not in {"-", "None", "No"}:
                    cl_meta = {
                        "cl_id": cover_letter_id,
                        "registry_bucket": "Unindexed",
                        "status": "Attached",
                        "date": date_sent_str,
                        "target": company,
                        "paired_cv_id": cv_id,
                        "external_filename": None,
                        "path": None,
                        "sha256_short": None,
                        "full_sha256": None,
                        "registry_indexed": False,
                        "notes": [],
                    }

                notes_items = [part.strip() for part in re.split(r"\s*[;|]\s*|\n+", notes) if part.strip()]
                qa_count = len(details["qa_pairs"]) if details else 0

                applications.append({
                    "row_key": f"row-{idx}-{re.sub(r'[^a-z0-9]+', '-', company.lower()).strip('-')}",
                    "row_index": idx,
                    "company": company,
                    "contact_name": contact_name,
                    "email": email_field or "-",
                    "contact_email": contact_email,
                    "channel": channel,
                    "portal_url": portal_url,
                    "raw_city": raw_city,
                    "region_bucket": region_bucket,
                    "sub_city": sub_city,
                    "segment": segment,
                    "cv_id": cv_id,
                    "cv_track": cv_track,
                    "cover_letter_id": cover_letter_id,
                    "date_sent": sent_date.isoformat() if sent_date else date_sent_str,
                    "angle": angle,
                    "status": status,
                    "raw_status": raw_status,
                    "followup_date": followup_date.isoformat() if followup_date else followup_str,
                    "days_since_sent": days_since,
                    "business_days_since_sent": bdays_since,
                    "days_overdue": days_overdue,
                    "followup_eligible": eligible,
                    "followup_due": followup_due,
                    "ghosting_risk": ghosting_risk,
                    "verify_sent": verify_sent,
                    "notes": notes,
                    "notes_items": notes_items,
                    "has_answers": qa_count > 0,
                    "answers_count": qa_count,
                    "cv_meta": cv_meta,
                    "cl_meta": cl_meta,
                    "answers_entry": details,
                })

    applications.sort(key=lambda r: (r["date_sent"] or "", r["row_index"]), reverse=True)

    status_counts = Counter(r["status"] for r in applications)
    city_counts = Counter(r["region_bucket"] for r in applications)
    sub_city_counts = Counter(r["sub_city"] for r in applications)
    track_counts = Counter(r["cv_track"] for r in applications if r["cv_track"] and r["cv_track"] != "-")
    channel_counts = Counter(r["channel"] for r in applications)
    daily_counts = Counter(r["date_sent"] for r in applications if re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["date_sent"] or ""))

    # Keep top 7 city/work-mode buckets, collapse remainder into Other
    by_city_sorted = city_counts.most_common()
    if len(by_city_sorted) > 8:
        top_cities = [{"name": k, "count": v} for k, v in by_city_sorted[:7]]
        other_sum = sum(v for _, v in by_city_sorted[7:])
        top_cities.append({"name": "Other", "count": other_sum})
    else:
        top_cities = [{"name": k, "count": v} for k, v in by_city_sorted]

    def _brief(r: dict[str, Any]) -> dict[str, Any]:
        return {
            "row_key": r["row_key"],
            "company": r["company"],
            "segment": r["segment"],
            "status": r["status"],
            "raw_status": r["raw_status"],
            "date_sent": r["date_sent"],
            "followup_date": r["followup_date"],
            "days_since_sent": r["days_since_sent"],
            "business_days_since_sent": r["business_days_since_sent"],
            "days_overdue": r["days_overdue"],
            "followup_eligible": r["followup_eligible"],
            "channel": r["channel"],
            "region_bucket": r["region_bucket"],
        }

    followup_alerts = [_brief(r) for r in applications if r["followup_due"]]
    ghost_alerts = [_brief(r) for r in applications if r["ghosting_risk"]]
    verify_alerts = [_brief(r) for r in applications if r["verify_sent"]]

    active_stages = {"Submitted", "Under Consideration", "Calls", "Screening", "Interview", "Offer", "Scheduled"}
    in_motion_active = sum(status_counts[s] for s in ("Under Consideration", "Calls", "Screening", "Interview", "Offer"))
    no_reply_after_screen = status_counts["No Reply After Screen"]

    payload: dict[str, Any] = {
        "generated_at": now_dt.strftime("%Y-%m-%d %H:%M:%S"),
        "today": today.isoformat(),
        "timezone": tz_label,
        "weekend_days": sorted(eff_weekend),
        "demo_mode": demo_mode,
        "files_mtime": mtimes,
        "kpis": {
            "total_applications": len(applications),
            "unique_companies": len({r["company"].lower() for r in applications}),
            "active_pipeline": sum(status_counts[s] for s in active_stages),
            "submitted": status_counts["Submitted"],
            "under_consideration": status_counts["Under Consideration"],
            "calls": status_counts["Calls"],
            "screening": status_counts["Screening"],
            "no_reply_after_screen": no_reply_after_screen,
            "calls_and_screenings_total": in_motion_active + no_reply_after_screen,
            "interview": status_counts["Interview"],
            "offer": status_counts["Offer"],
            "scheduled": status_counts["Scheduled"],
            "no_reply_yet": status_counts["No Reply Yet"],
            "rejected": status_counts["Rejected"],
            "bounced_or_skipped": status_counts["Bounced"] + status_counts["Skipped"],
            "followup_due": len(followup_alerts),
            "ghosting_risk": len(ghost_alerts),
            "verify_sent": len(verify_alerts),
            "saved_answers_logged": sum(1 for r in applications if r["has_answers"]),
            "cover_letters_attached": sum(1 for r in applications if r["cl_meta"] is not None),
            "human_review_pending": len(review_items),
            "ghost_days_threshold": ghost_days,
            "followup_business_days_threshold": followup_workdays,
        },
        "funnel": [{"stage": st, "count": status_counts.get(st, 0)} for st in FUNNEL_STAGES],
        "by_city": by_city_sorted and top_cities or [],
        "by_sub_city": [{"name": k, "count": v} for k, v in sub_city_counts.most_common()],
        "by_cv_track": [{"name": k, "count": v} for k, v in track_counts.most_common()],
        "by_channel": [{"name": k, "count": v} for k, v in channel_counts.most_common()],
        "timeline_daily": [{"date": d, "count": daily_counts[d]} for d in sorted(daily_counts)],
        "alerts": {
            "followup_due": followup_alerts,
            "ghosting_risk": ghost_alerts,
            "verify_sent": verify_alerts,
            "human_review": review_items,
        },
        "applications": applications,
        "registries": {
            "cvs": list(cv_map.values()),
            "cover_letters": list(cl_map.values()),
            "answers_count": sum(r["answers_count"] for r in applications),
            "learned_answers_count": len(learned_answers),
        },
    }

    _CACHE[cache_key] = (mtimes, payload)
    return payload
