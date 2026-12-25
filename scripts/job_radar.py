#!/usr/bin/env python3
"""100% Python stdlib 9-ATS employer job radar + optional python-jobspy aggregator.

Zero hardcoded profession, regional, or company assumptions.
Filters against <data-dir>/tracker.csv and scores strictly from <data-dir>/preferences.json.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Callable

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import career_ops as co  # noqa: E402

HttpFetcher = Callable[[str, str, dict[str, str] | None, bytes | None, float], tuple[int, bytes]]

USER_AGENT = "AgentCareerKit-JobRadar/1.0 (+https://github.com/local/agent-career-kit)"


def default_http_fetch(
    url: str,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
    timeout: float = 15.0,
) -> tuple[int, bytes]:
    req_headers = {"User-Agent": USER_AGENT, "Accept": "application/json, application/xml, text/xml, */*"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=body, headers=req_headers, method=method.upper())
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return int(resp.status), resp.read()


def _clean_html(text: Any) -> str:
    if not text:
        return ""
    raw = str(text)
    cleaned = re.sub(r"<[^>]+>", " ", raw)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _make_job(
    *,
    ats: str,
    company: str,
    job_id: str,
    title: str,
    location: str,
    url: str,
    posted_at: str = "",
    department: str = "",
    description: str = "",
    remote: bool | None = None,
) -> dict[str, Any]:
    return {
        "ats": ats,
        "company": company,
        "id": str(job_id),
        "title": str(title).strip(),
        "location": str(location).strip(),
        "url": str(url).strip(),
        "posted_at": str(posted_at).strip(),
        "department": str(department).strip(),
        "description": _clean_html(description)[:2000],
        "remote": remote,
    }


# ---------------------------------------------------------------------------
# 9 Public ATS Connectors (100% stdlib urllib + json / ElementTree)
# ---------------------------------------------------------------------------

def fetch_workday(portal: dict[str, Any], fetcher: HttpFetcher, timeout: float) -> list[dict[str, Any]]:
    base_url = str(portal.get("base_url") or "").rstrip("/")
    tenant = str(portal.get("tenant") or "").strip()
    site = str(portal.get("site") or "").strip()
    company = str(portal.get("company") or tenant)
    limit = int(portal.get("limit", 20))
    search_text = str(portal.get("search_text") or "")

    url = portal.get("url") or f"{base_url}/wday/cxs/{tenant}/{site}/jobs"
    payload = json.dumps(
        {"appliedFacets": portal.get("applied_facets") or {}, "limit": limit, "offset": 0, "searchText": search_text}
    ).encode("utf-8")
    _, data = fetcher(str(url), "POST", {"Content-Type": "application/json"}, payload, timeout)
    parsed = json.loads(data.decode("utf-8", errors="replace"))
    jobs: list[dict[str, Any]] = []
    for item in parsed.get("jobPostings") or []:
        ext_path = str(item.get("externalPath") or "")
        job_url = f"{base_url}/{site}{ext_path}" if (base_url and ext_path.startswith("/")) else ext_path
        bullets = item.get("bulletFields") or []
        job_id = str(bullets[0]) if bullets else ext_path
        jobs.append(
            _make_job(
                ats="workday",
                company=company,
                job_id=job_id,
                title=item.get("title") or "",
                location=item.get("locationsText") or "",
                url=job_url,
                posted_at=item.get("postedOn") or "",
            )
        )
    return jobs


def fetch_oracle_hcm(portal: dict[str, Any], fetcher: HttpFetcher, timeout: float) -> list[dict[str, Any]]:
    base_url = str(portal.get("base_url") or "").rstrip("/")
    site_number = str(portal.get("site_number") or portal.get("site") or "CX_1").strip()
    company = str(portal.get("company") or site_number)
    limit = int(portal.get("limit", 25))
    finder = f"findReqs;siteNumber={site_number},limit={limit}"
    url = (
        portal.get("url")
        or f"{base_url}/hcmRestApi/resources/latest/recruitingCEJobRequisitions"
        f"?onlyData=true&expand=requisitionList.secondaryLocations&finder={urllib.parse.quote(finder, safe=';=,')}"
    )
    _, data = fetcher(str(url), "GET", None, None, timeout)
    parsed = json.loads(data.decode("utf-8", errors="replace"))
    items = parsed.get("items") or []
    req_list: list[dict[str, Any]] = []
    for block in items:
        if isinstance(block, dict) and isinstance(block.get("requisitionList"), list):
            req_list.extend(block["requisitionList"])
        elif isinstance(block, dict) and block.get("Title"):
            req_list.append(block)

    jobs: list[dict[str, Any]] = []
    for req in req_list:
        req_id = str(req.get("Id") or req.get("RequisitionNumber") or "")
        job_url = f"{base_url}/hcmUI/CandidateExperience/en/sites/{site_number}/job/{req_id}" if (base_url and req_id) else ""
        jobs.append(
            _make_job(
                ats="oracle_hcm",
                company=company,
                job_id=req_id,
                title=req.get("Title") or "",
                location=req.get("PrimaryLocation") or "",
                url=job_url,
                posted_at=req.get("PostedDate") or "",
                department=req.get("Department") or req.get("Organization") or "",
                description=req.get("ShortDescriptionStr") or req.get("ExternalDescriptionStr") or "",
            )
        )
    return jobs


def fetch_smartrecruiters(portal: dict[str, Any], fetcher: HttpFetcher, timeout: float) -> list[dict[str, Any]]:
    slug = str(portal.get("slug") or "").strip()
    company = str(portal.get("company") or slug)
    limit = int(portal.get("limit", 100))
    url = portal.get("url") or f"https://api.smartrecruiters.com/v1/companies/{urllib.parse.quote(slug)}/postings?limit={limit}"
    _, data = fetcher(str(url), "GET", None, None, timeout)
    parsed = json.loads(data.decode("utf-8", errors="replace"))
    jobs: list[dict[str, Any]] = []
    for item in parsed.get("content") or []:
        loc = item.get("location") if isinstance(item.get("location"), dict) else {}
        loc_parts = [p for p in (loc.get("city"), loc.get("region"), loc.get("country")) if p]
        dept = item.get("department") if isinstance(item.get("department"), dict) else {}
        job_id = str(item.get("id") or "")
        job_url = item.get("ref") or (f"https://jobs.smartrecruiters.com/{slug}/{job_id}" if job_id else "")
        jobs.append(
            _make_job(
                ats="smartrecruiters",
                company=company,
                job_id=job_id,
                title=item.get("name") or "",
                location=", ".join(str(p) for p in loc_parts),
                url=str(job_url),
                posted_at=item.get("releasedDate") or "",
                department=str(dept.get("label") or ""),
                remote=loc.get("remote"),
            )
        )
    return jobs


def fetch_workable(portal: dict[str, Any], fetcher: HttpFetcher, timeout: float) -> list[dict[str, Any]]:
    slug = str(portal.get("slug") or "").strip()
    company = str(portal.get("company") or slug)
    url = portal.get("url") or f"https://apply.workable.com/api/v3/accounts/{urllib.parse.quote(slug)}/jobs"
    payload = json.dumps(
        {
            "query": str(portal.get("query") or ""),
            "location": portal.get("location") or [],
            "department": portal.get("department") or [],
            "worktype": portal.get("worktype") or [],
            "remote": portal.get("remote") or [],
        }
    ).encode("utf-8")
    _, data = fetcher(str(url), "POST", {"Content-Type": "application/json"}, payload, timeout)
    parsed = json.loads(data.decode("utf-8", errors="replace"))
    jobs: list[dict[str, Any]] = []
    for item in parsed.get("results") or []:
        loc = item.get("location") if isinstance(item.get("location"), dict) else {}
        loc_parts = [p for p in (loc.get("city"), loc.get("region"), loc.get("country")) if p]
        shortcode = str(item.get("shortcode") or item.get("id") or "")
        dept_raw = item.get("department")
        dept_str = ", ".join(str(d) for d in dept_raw) if isinstance(dept_raw, list) else str(dept_raw or "")
        jobs.append(
            _make_job(
                ats="workable",
                company=company,
                job_id=shortcode,
                title=item.get("title") or "",
                location=", ".join(str(p) for p in loc_parts),
                url=f"https://apply.workable.com/{slug}/j/{shortcode}/" if shortcode else "",
                posted_at=item.get("published") or "",
                department=dept_str,
                remote=item.get("remote"),
            )
        )
    return jobs


def fetch_recruitee(portal: dict[str, Any], fetcher: HttpFetcher, timeout: float) -> list[dict[str, Any]]:
    slug = str(portal.get("slug") or "").strip()
    company = str(portal.get("company") or slug)
    url = portal.get("url") or f"https://{slug}.recruitee.com/api/offers/"
    _, data = fetcher(str(url), "GET", None, None, timeout)
    parsed = json.loads(data.decode("utf-8", errors="replace"))
    jobs: list[dict[str, Any]] = []
    for item in parsed.get("offers") or []:
        loc = item.get("location") or ", ".join(p for p in (item.get("city"), item.get("country")) if p)
        jobs.append(
            _make_job(
                ats="recruitee",
                company=company,
                job_id=str(item.get("id") or item.get("slug") or ""),
                title=item.get("title") or "",
                location=str(loc or ""),
                url=item.get("careers_url") or "",
                posted_at=item.get("created_at") or "",
                department=item.get("department") or "",
                description=item.get("description") or "",
                remote=item.get("remote"),
            )
        )
    return jobs


def fetch_personio(portal: dict[str, Any], fetcher: HttpFetcher, timeout: float) -> list[dict[str, Any]]:
    slug = str(portal.get("slug") or "").strip()
    company = str(portal.get("company") or slug)
    url = portal.get("url") or f"https://{slug}.jobs.personio.de/xml"
    _, data = fetcher(str(url), "GET", {"Accept": "application/xml, text/xml"}, None, timeout)
    root = ET.fromstring(data.decode("utf-8", errors="replace"))
    jobs: list[dict[str, Any]] = []
    for pos in root.findall(".//position"):
        def _text(tag: str) -> str:
            elem = pos.find(tag)
            return elem.text.strip() if (elem is not None and elem.text) else ""

        pos_id = _text("id")
        desc_parts = [
            (d.text or "").strip()
            for d in pos.findall(".//jobDescription/value")
            if d.text and d.text.strip()
        ]
        jobs.append(
            _make_job(
                ats="personio",
                company=company,
                job_id=pos_id,
                title=_text("name"),
                location=_text("office"),
                url=f"https://{slug}.jobs.personio.de/job/{pos_id}" if pos_id else "",
                posted_at=_text("createdAt"),
                department=_text("department") or _text("recruitingCategory"),
                description=" ".join(desc_parts),
            )
        )
    return jobs


def fetch_greenhouse(portal: dict[str, Any], fetcher: HttpFetcher, timeout: float) -> list[dict[str, Any]]:
    slug = str(portal.get("slug") or "").strip()
    company = str(portal.get("company") or slug)
    url = portal.get("url") or f"https://boards-api.greenhouse.io/v1/boards/{urllib.parse.quote(slug)}/jobs?content=true"
    _, data = fetcher(str(url), "GET", None, None, timeout)
    parsed = json.loads(data.decode("utf-8", errors="replace"))
    jobs: list[dict[str, Any]] = []
    for item in parsed.get("jobs") or []:
        loc = item.get("location") if isinstance(item.get("location"), dict) else {}
        depts = [d.get("name", "") for d in (item.get("departments") or []) if isinstance(d, dict) and d.get("name")]
        jobs.append(
            _make_job(
                ats="greenhouse",
                company=company,
                job_id=str(item.get("id") or ""),
                title=item.get("title") or "",
                location=str(loc.get("name") or ""),
                url=item.get("absolute_url") or "",
                posted_at=item.get("updated_at") or "",
                department=", ".join(depts),
                description=item.get("content") or "",
            )
        )
    return jobs


def fetch_lever(portal: dict[str, Any], fetcher: HttpFetcher, timeout: float) -> list[dict[str, Any]]:
    slug = str(portal.get("slug") or "").strip()
    company = str(portal.get("company") or slug)
    url = portal.get("url") or f"https://api.lever.co/v0/postings/{urllib.parse.quote(slug)}?mode=json"
    _, data = fetcher(str(url), "GET", None, None, timeout)
    parsed = json.loads(data.decode("utf-8", errors="replace"))
    postings = parsed if isinstance(parsed, list) else (parsed.get("postings") or [])
    jobs: list[dict[str, Any]] = []
    for item in postings:
        cats = item.get("categories") if isinstance(item.get("categories"), dict) else {}
        created_ms = item.get("createdAt")
        posted_at = ""
        if isinstance(created_ms, (int, float)) and created_ms > 0:
            posted_at = dt.datetime.fromtimestamp(created_ms / 1000.0, tz=dt.timezone.utc).date().isoformat()
        elif isinstance(created_ms, str):
            posted_at = created_ms
        workplace = str(item.get("workplaceType") or "").lower()
        jobs.append(
            _make_job(
                ats="lever",
                company=company,
                job_id=str(item.get("id") or ""),
                title=item.get("text") or "",
                location=str(cats.get("location") or ""),
                url=item.get("hostedUrl") or item.get("applyUrl") or "",
                posted_at=posted_at,
                department=str(cats.get("team") or cats.get("department") or ""),
                description=item.get("descriptionPlain") or item.get("description") or "",
                remote=("remote" in workplace) if workplace else None,
            )
        )
    return jobs


def fetch_ashby(portal: dict[str, Any], fetcher: HttpFetcher, timeout: float) -> list[dict[str, Any]]:
    slug = str(portal.get("slug") or "").strip()
    company = str(portal.get("company") or slug)
    url = portal.get("url") or f"https://api.ashbyhq.com/posting-api/job-board/{urllib.parse.quote(slug)}"
    _, data = fetcher(str(url), "GET", None, None, timeout)
    parsed = json.loads(data.decode("utf-8", errors="replace"))
    jobs: list[dict[str, Any]] = []
    for item in parsed.get("jobs") or []:
        jobs.append(
            _make_job(
                ats="ashby",
                company=company,
                job_id=str(item.get("id") or ""),
                title=item.get("title") or "",
                location=str(item.get("location") or ""),
                url=item.get("jobUrl") or item.get("applyUrl") or "",
                posted_at=item.get("publishedAt") or "",
                department=str(item.get("department") or item.get("team") or ""),
                description=item.get("descriptionPlain") or item.get("descriptionHtml") or "",
                remote=item.get("isRemote"),
            )
        )
    return jobs


ATS_CONNECTORS: dict[str, Callable[[dict[str, Any], HttpFetcher, float], list[dict[str, Any]]]] = {
    "workday": fetch_workday,
    "oracle_hcm": fetch_oracle_hcm,
    "smartrecruiters": fetch_smartrecruiters,
    "workable": fetch_workable,
    "recruitee": fetch_recruitee,
    "personio": fetch_personio,
    "greenhouse": fetch_greenhouse,
    "lever": fetch_lever,
    "ashby": fetch_ashby,
}


# ---------------------------------------------------------------------------
# Optional python-jobspy Aggregator (Zero Hardcoded Regional/Tech Defaults)
# ---------------------------------------------------------------------------

def fetch_jobspy_jobs(prefs: dict[str, Any], locale_data: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    try:
        from jobspy import scrape_jobs  # type: ignore[import-not-found]
    except ImportError:
        return [], {
            "enabled": True,
            "available": False,
            "warning": "Optional package 'python-jobspy' is not installed. Skipping aggregator; direct ATS radar still ran.",
        }

    radar_cfg = prefs.get("radar") if isinstance(prefs.get("radar"), dict) else {}
    search_cfg = prefs.get("job_search") if isinstance(prefs.get("job_search"), dict) else {}
    queries = radar_cfg.get("queries") or search_cfg.get("target_roles") or prefs.get("target_roles") or []
    locations = radar_cfg.get("locations") or search_cfg.get("locations") or prefs.get("target_locations") or []
    sites = radar_cfg.get("sites") or locale_data.get("jobspy_sites") or ["indeed", "linkedin"]
    country_indeed = radar_cfg.get("country_indeed") or locale_data.get("country_indeed") or ""
    results_wanted = int(radar_cfg.get("results_wanted", 15))
    hours_old = int(radar_cfg.get("hours_old", 72))

    if not queries or not locations:
        return [], {
            "enabled": True,
            "available": True,
            "warning": "No queries or locations configured in preferences.json; skipping jobspy.",
        }

    collected: list[dict[str, Any]] = []
    errors: list[str] = []
    for query in queries:
        for loc in locations:
            kwargs: dict[str, Any] = {
                "site_name": sites,
                "search_term": str(query),
                "location": str(loc),
                "results_wanted": results_wanted,
                "hours_old": hours_old,
            }
            if country_indeed:
                kwargs["country_indeed"] = str(country_indeed)
            try:
                df = scrape_jobs(**kwargs)
                if df is not None and not df.empty:
                    for rec in df.to_dict(orient="records"):
                        collected.append(
                            _make_job(
                                ats=f"jobspy:{rec.get('site', 'unknown')}",
                                company=str(rec.get("company") or ""),
                                job_id=str(rec.get("id") or ""),
                                title=str(rec.get("title") or ""),
                                location=str(rec.get("location") or loc),
                                url=str(rec.get("job_url") or ""),
                                posted_at=str(rec.get("date_posted") or ""),
                                description=str(rec.get("description") or ""),
                                remote=bool(rec.get("is_remote")) if rec.get("is_remote") is not None else None,
                            )
                        )
            except Exception as exc:
                errors.append(f"jobspy({query!r}, {loc!r}): {exc}")

    return collected, {"enabled": True, "available": True, "fetched": len(collected), "errors": errors}


# ---------------------------------------------------------------------------
# Filtering & Scoring (100% Driven by preferences.json + tracker.csv)
# ---------------------------------------------------------------------------

def _match_signal(pattern: str, haystack: str) -> bool:
    pat = pattern.strip()
    if not pat:
        return False
    if pat.startswith("regex:"):
        try:
            return re.search(pat[6:], haystack, flags=re.IGNORECASE) is not None
        except re.error:
            return False
    return pat.lower() in haystack.lower()


def filter_and_score_jobs(
    jobs: list[dict[str, Any]],
    tracker_rows: list[dict[str, str]],
    prefs: dict[str, Any],
    locale_data: dict[str, Any],
) -> dict[str, Any]:
    max_per_company = co.get_max_roles_per_company(prefs)
    active_rows = [r for r in tracker_rows if co.is_active_row(r)]

    company_active_rows: dict[str, list[dict[str, str]]] = {}
    for row in active_rows:
        norm_co = co.normalize_company(co.get_row_company(row), prefs, locale_data)
        if norm_co:
            company_active_rows.setdefault(norm_co, []).append(row)

    radar_cfg = prefs.get("radar") if isinstance(prefs.get("radar"), dict) else {}
    positive_signals = radar_cfg.get("positive_signals") or prefs.get("positive_signals") or []
    hard_exclusions = radar_cfg.get("hard_exclusions") or prefs.get("hard_exclusions") or []
    target_locations = radar_cfg.get("locations") or prefs.get("target_locations") or []

    accepted: list[dict[str, Any]] = []
    filtered_out: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, str]] = set()

    for job in jobs:
        norm_co = co.normalize_company(job.get("company"), prefs, locale_data)
        norm_title = co.normalize_text(job.get("title"))
        dedupe_key = (norm_co, norm_title)
        if dedupe_key in seen_keys:
            filtered_out.append({**job, "filter_reason": "duplicate_in_batch"})
            continue
        seen_keys.add(dedupe_key)

        existing_for_co = company_active_rows.get(norm_co, [])
        if norm_co and len(existing_for_co) >= max_per_company:
            filtered_out.append({**job, "filter_reason": "company_role_cap_reached"})
            continue

        dup_found = False
        for existing in existing_for_co:
            sim = co.role_similarity(str(job.get("title") or ""), co.get_row_role(existing))
            if sim["duplicate"]:
                filtered_out.append({**job, "filter_reason": "duplicate_tracked_role"})
                dup_found = True
                break
        if dup_found:
            continue

        haystack = " ".join(
            [
                str(job.get("title") or ""),
                str(job.get("location") or ""),
                str(job.get("department") or ""),
                str(job.get("description") or ""),
            ]
        )

        excluded_reason: str | None = None
        for excl in hard_exclusions:
            if isinstance(excl, str):
                if _match_signal(excl, haystack):
                    excluded_reason = f"hard_exclusion:{excl}"
                    break
            elif isinstance(excl, dict):
                pat = str(excl.get("pattern") or excl.get("term") or "")
                if pat and _match_signal(pat, haystack):
                    excluded_reason = str(excl.get("reason") or f"hard_exclusion:{pat}")
                    break
        if excluded_reason:
            filtered_out.append({**job, "filter_reason": excluded_reason})
            continue

        score = 0.0
        matched_signals: list[str] = []
        for sig in positive_signals:
            if isinstance(sig, str):
                if _match_signal(sig, haystack):
                    score += 2.0 if _match_signal(sig, str(job.get("title") or "")) else 1.0
                    matched_signals.append(sig)
            elif isinstance(sig, dict):
                pat = str(sig.get("pattern") or sig.get("term") or "")
                weight = float(sig.get("weight", 1.0))
                if pat and _match_signal(pat, haystack):
                    score += weight * (1.5 if _match_signal(pat, str(job.get("title") or "")) else 1.0)
                    matched_signals.append(pat)

        for loc in target_locations:
            loc_str = str(loc)
            if loc_str and _match_signal(loc_str, str(job.get("location") or "")):
                score += 1.0
                matched_signals.append(f"location:{loc_str}")
                break

        accepted.append(
            {
                **job,
                "normalized_company": norm_co,
                "score": round(score, 2),
                "matched_signals": matched_signals,
            }
        )

    accepted.sort(key=lambda item: (-item["score"], item["company"].lower(), item["title"].lower()))
    return {
        "accepted": accepted,
        "filtered_out": filtered_out,
        "counts": {
            "total_fetched": len(jobs),
            "accepted": len(accepted),
            "filtered_out": len(filtered_out),
        },
    }


def run_radar(
    *,
    root: Path,
    data_dir: Path,
    portals_path: Path | None = None,
    use_jobspy: bool = False,
    timeout: float = 15.0,
    max_workers: int = 6,
    fetcher: HttpFetcher = default_http_fetch,
) -> dict[str, Any]:
    profile = co.load_json_safe(data_dir / "profile.json", {})
    prefs = co.load_json_safe(data_dir / "preferences.json", {})
    locale_data = co.load_locale(root, prefs, profile)
    tracker_rows = co.read_tracker_rows(data_dir)

    p_path = portals_path or (data_dir / "portals.json")
    raw_portals = co.load_json_safe(p_path, [])
    if isinstance(raw_portals, dict):
        portals_list = raw_portals.get("portals") or raw_portals.get("employers") or []
    elif isinstance(raw_portals, list):
        portals_list = raw_portals
    else:
        portals_list = []

    fetched_jobs: list[dict[str, Any]] = []
    portal_reports: list[dict[str, Any]] = []

    def _run_one(portal: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        ats = str(portal.get("ats") or "").strip().lower()
        company = str(portal.get("company") or portal.get("slug") or portal.get("tenant") or "unknown")
        if portal.get("enabled") is False:
            return {"company": company, "ats": ats, "status": "disabled", "count": 0}, []
        connector = ATS_CONNECTORS.get(ats)
        if connector is None:
            return {"company": company, "ats": ats, "status": "unsupported_ats", "count": 0}, []
        try:
            items = connector(portal, fetcher, timeout)
            return {"company": company, "ats": ats, "status": "ok", "count": len(items)}, items
        except Exception as exc:
            return {"company": company, "ats": ats, "status": "error", "error": str(exc), "count": 0}, []

    if portals_list:
        workers = max(1, min(max_workers, len(portals_list)))
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(_run_one, p) for p in portals_list if isinstance(p, dict)]
            for fut in concurrent.futures.as_completed(futures):
                report, items = fut.result()
                portal_reports.append(report)
                fetched_jobs.extend(items)

    jobspy_report: dict[str, Any] | None = None
    if use_jobspy:
        js_jobs, jobspy_report = fetch_jobspy_jobs(prefs, locale_data)
        fetched_jobs.extend(js_jobs)

    scored = filter_and_score_jobs(fetched_jobs, tracker_rows, prefs, locale_data)
    result: dict[str, Any] = {
        "ok": True,
        "supported_ats": sorted(ATS_CONNECTORS.keys()),
        "portals": portal_reports,
        "counts": scored["counts"],
        "jobs": scored["accepted"],
        "filtered_out": scored["filtered_out"],
    }
    if jobspy_report is not None:
        result["jobspy"] = jobspy_report
    return result


def build_parser() -> argparse.ArgumentParser:
    default_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="100% stdlib 9-ATS employer job radar.")
    parser.add_argument("--root", default=str(default_root), help="Repository root directory.")
    parser.add_argument("--data-dir", default=None, help="Private data directory (defaults to <root>/private).")
    parser.add_argument("--portals", default=None, help="Path to portals.json (defaults to <data-dir>/portals.json).")
    parser.add_argument("--use-jobspy", action="store_true", help="Optionally query python-jobspy if installed.")
    parser.add_argument("--timeout", type=float, default=15.0, help="HTTP request timeout in seconds.")
    parser.add_argument("--max-workers", type=int, default=6, help="Max concurrent ATS requests.")
    parser.add_argument("--output", default=None, help="Optional JSON output file path.")
    return parser


def main(argv: list[str] | None = None) -> int:
    co.configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    data_dir = Path(args.data_dir).resolve() if args.data_dir else (root / "private")
    portals_path = Path(args.portals).resolve() if args.portals else (data_dir / "portals.json")

    result = run_radar(
        root=root,
        data_dir=data_dir,
        portals_path=portals_path,
        use_jobspy=bool(args.use_jobspy),
        timeout=float(args.timeout),
        max_workers=int(args.max_workers),
    )
    if args.output:
        co.atomic_write_json(Path(args.output).resolve(), result)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
