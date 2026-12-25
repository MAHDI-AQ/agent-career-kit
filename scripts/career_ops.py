#!/usr/bin/env python3
"""Generalized, 100% Python stdlib career operations CLI.

Zero hardcoded profession, regional, currency, or timezone assumptions.
All configuration loads dynamically from <data-dir>/profile.json,
<data-dir>/preferences.json, and <root>/locales/<locale>.json.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import difflib
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None  # type: ignore[assignment]


DEFAULT_TRACKER_COLUMNS = [
    "id",
    "date",
    "company",
    "normalized_company",
    "role",
    "city",
    "track",
    "portal",
    "status",
    "expected_salary",
    "followup_date",
    "url",
    "cv_file",
    "notes",
]

INACTIVE_STATUSES = {
    "skipped",
    "skip",
    "bounced",
    "bounce",
    "withdrawn",
    "draft",
    "cancelled",
    "canceled",
}

LEGAL_SUFFIXES = {
    "inc",
    "incorporated",
    "llc",
    "ltd",
    "limited",
    "corp",
    "corporation",
    "co",
    "company",
    "plc",
    "gmbh",
    "ag",
    "sa",
    "sarl",
    "sas",
    "bv",
    "nv",
    "pty",
    "group",
    "holdings",
    "holding",
    "international",
    "intl",
    "global",
    "technologies",
    "technology",
    "solutions",
    "services",
    "healthcare",
    "health",
    "medical",
    "partners",
    "llp",
}

PLACEHOLDER_PATTERNS = [
    re.compile(r"\{\{[^{}]+\}\}"),
    re.compile(r"\[(?:INSERT|TODO|TBD|YOUR|FILL|PLACEHOLDER)[^\]]*\]", re.IGNORECASE),
    re.compile(r"<(?:YOUR|INSERT|TODO|TBD)[_A-Z0-9 -]*>", re.IGNORECASE),
    re.compile(r"\b(?:TODO|FIXME|TBD)\s*:", re.IGNORECASE),
]

DEFAULT_DOCX_NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}


def configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def normalize_text(value: Any) -> str:
    """Normalize text for safe comparisons across Unicode scripts."""
    if value is None:
        return ""
    text = str(value).strip().lower()
    text = re.sub(r"[^\w\s\u0600-\u06FF\u0590-\u05FF]", " ", text)
    text = re.sub(r"[\s_]+", " ", text).strip()
    return text


def tokenize(value: Any) -> set[str]:
    norm = normalize_text(value)
    if not norm:
        return set()
    return {tok for tok in norm.split(" ") if tok}


def role_similarity(role_a: str, role_b: str) -> dict[str, float | bool]:
    norm_a = normalize_text(role_a)
    norm_b = normalize_text(role_b)
    if not norm_a or not norm_b:
        return {"exact": False, "jaccard": 0.0, "overlap": 0.0, "duplicate": False}
    if norm_a == norm_b:
        return {"exact": True, "jaccard": 1.0, "overlap": 1.0, "duplicate": True}
    toks_a = tokenize(norm_a)
    toks_b = tokenize(norm_b)
    if not toks_a or not toks_b:
        return {"exact": False, "jaccard": 0.0, "overlap": 0.0, "duplicate": False}
    inter = len(toks_a & toks_b)
    union = len(toks_a | toks_b)
    min_len = min(len(toks_a), len(toks_b))
    jaccard = inter / union if union else 0.0
    overlap = inter / min_len if min_len else 0.0
    is_dup = (jaccard >= 0.70) or (overlap >= 0.85)
    return {
        "exact": False,
        "jaccard": round(jaccard, 4),
        "overlap": round(overlap, 4),
        "duplicate": is_dup,
    }


def load_json_safe(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return {} if default is None else default
    raw = path.read_text(encoding="utf-8-sig")
    if not raw.strip():
        return {} if default is None else default
    return json.loads(raw)


def atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def atomic_write_json(path: Path, payload: Any) -> None:
    serialized = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    atomic_write_text(path, serialized)


def load_locale(root: Path, prefs: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
    locale_code = (
        prefs.get("locale")
        or profile.get("locale")
        or (profile.get("identity") or {}).get("locale")
        or ""
    )
    if not locale_code:
        return {}
    candidates = [
        root / "locales" / f"{locale_code}.json",
        root / "locales" / f"{locale_code.lower()}.json",
        root / "locales" / f"{locale_code.replace('-', '_').lower()}.json",
    ]
    for cand in candidates:
        if cand.exists():
            data = load_json_safe(cand, {})
            if isinstance(data, dict):
                return data
    return {}


def build_alias_map(prefs: dict[str, Any], locale_data: dict[str, Any]) -> dict[str, str]:
    merged: dict[str, str] = {}
    for source in (locale_data.get("company_aliases"), prefs.get("company_aliases")):
        if not isinstance(source, dict):
            continue
        for key, val in source.items():
            if isinstance(val, list):
                canonical = normalize_company_base(key)
                for alias in val:
                    norm_alias = normalize_company_base(alias)
                    if norm_alias:
                        merged[norm_alias] = canonical
            elif isinstance(val, str):
                norm_key = normalize_company_base(key)
                norm_val = normalize_company_base(val)
                if norm_key and norm_val:
                    merged[norm_key] = norm_val
    return merged


def normalize_company_base(name: Any) -> str:
    norm = normalize_text(name)
    if not norm:
        return ""
    tokens = [t for t in norm.split(" ") if t]
    while len(tokens) > 1 and tokens[-1] in LEGAL_SUFFIXES:
        tokens.pop()
    return " ".join(tokens)


def normalize_company(
    name: Any,
    prefs: dict[str, Any] | None = None,
    locale_data: dict[str, Any] | None = None,
) -> str:
    base = normalize_company_base(name)
    if not base:
        return ""
    aliases = build_alias_map(prefs or {}, locale_data or {})
    return aliases.get(base, base)


def resolve_today(today_arg: str | None, prefs: dict[str, Any], locale_data: dict[str, Any]) -> str:
    if today_arg:
        dt.date.fromisoformat(today_arg)
        return today_arg
    tz_name = prefs.get("timezone") or locale_data.get("timezone")
    if tz_name and ZoneInfo is not None:
        try:
            return dt.datetime.now(ZoneInfo(str(tz_name))).date().isoformat()
        except Exception:
            pass
    return dt.datetime.now(dt.timezone.utc).date().isoformat()


def get_profile_tracks(profile: dict[str, Any]) -> list[str]:
    tracks_obj = profile.get("tracks") or profile.get("cv_tracks")
    if isinstance(tracks_obj, dict) and tracks_obj:
        return [str(k) for k in tracks_obj.keys()]
    if isinstance(tracks_obj, list) and tracks_obj:
        out: list[str] = []
        for item in tracks_obj:
            if isinstance(item, str) and item.strip():
                out.append(item.strip())
            elif isinstance(item, dict):
                tid = item.get("id") or item.get("name") or item.get("key")
                if tid:
                    out.append(str(tid))
        if out:
            return out
    return ["primary"]


def default_track_for_profile(profile: dict[str, Any]) -> str:
    tracks = get_profile_tracks(profile)
    if "primary" in tracks:
        return "primary"
    return tracks[0]


def read_tracker_rows(data_dir: Path) -> list[dict[str, str]]:
    tracker_path = data_dir / "tracker.csv"
    if not tracker_path.exists():
        return []
    raw = tracker_path.read_text(encoding="utf-8-sig")
    if not raw.strip():
        return []
    reader = csv.DictReader(io.StringIO(raw))
    rows: list[dict[str, str]] = []
    for row in reader:
        cleaned = {str(k).strip(): (v.strip() if isinstance(v, str) else "") for k, v in row.items() if k is not None}
        if any(cleaned.values()):
            rows.append(cleaned)
    return rows


def get_row_company(row: dict[str, str]) -> str:
    return row.get("company") or row.get("employer") or row.get("Company") or ""


def get_row_role(row: dict[str, str]) -> str:
    return row.get("role") or row.get("title") or row.get("Role") or ""


def get_row_date(row: dict[str, str]) -> str:
    return row.get("date") or row.get("applied_date") or row.get("Date") or ""


def get_row_status(row: dict[str, str]) -> str:
    return (row.get("status") or row.get("Status") or "applied").strip().lower()


def get_row_track(row: dict[str, str]) -> str:
    return (row.get("track") or row.get("cv_track") or row.get("Track") or "").strip()


def get_row_portal(row: dict[str, str]) -> str:
    return (row.get("portal") or row.get("channel") or row.get("Portal") or "").strip().lower()


def is_active_row(row: dict[str, str]) -> bool:
    status = get_row_status(row)
    return status not in INACTIVE_STATUSES


def get_max_roles_per_company(prefs: dict[str, Any]) -> int:
    rules = prefs.get("application_rules") if isinstance(prefs.get("application_rules"), dict) else {}
    val = rules.get("max_roles_per_company", prefs.get("max_roles_per_company", 2))
    try:
        return max(1, int(val))
    except (TypeError, ValueError):
        return 2


def get_same_company_track_lock(prefs: dict[str, Any]) -> bool:
    rules = prefs.get("application_rules") if isinstance(prefs.get("application_rules"), dict) else {}
    val = rules.get("same_company_track_lock", prefs.get("same_company_track_lock", True))
    return bool(val)


def get_pace_caps(prefs: dict[str, Any]) -> dict[str, int]:
    caps = prefs.get("pace_caps") if isinstance(prefs.get("pace_caps"), dict) else {}
    return {
        "daily_soft_cap": int(caps.get("daily_soft_cap", 8)),
        "weekly_soft_cap": int(caps.get("weekly_soft_cap", 35)),
        "direct_daily_cap": int(caps.get("direct_daily_cap", 6)),
        "linkedin_daily_cap": int(caps.get("linkedin_daily_cap", 5)),
    }


def calculate_expected_salary(
    city: str,
    prefs: dict[str, Any],
    locale_data: dict[str, Any],
) -> dict[str, Any] | None:
    policy = prefs.get("salary_policy") if isinstance(prefs.get("salary_policy"), dict) else {}
    zones = policy.get("zones")
    if not zones:
        return None

    default_currency = (
        policy.get("currency")
        or locale_data.get("currency")
        or ""
    )
    default_period = policy.get("period") or "annual"
    city_norm = normalize_text(city)

    zone_entries: list[tuple[str, dict[str, Any]]] = []
    if isinstance(zones, dict):
        for zname, zcfg in zones.items():
            if isinstance(zcfg, dict):
                zone_entries.append((str(zname), zcfg))
    elif isinstance(zones, list):
        for zcfg in zones:
            if isinstance(zcfg, dict):
                zone_entries.append((str(zcfg.get("name") or zcfg.get("id") or "zone"), zcfg))

    matched_name: str | None = None
    matched_cfg: dict[str, Any] | None = None
    default_entry: tuple[str, dict[str, Any]] | None = None

    for zname, zcfg in zone_entries:
        if normalize_text(zname) in {"default", "other", "fallback"} or zcfg.get("default") is True:
            default_entry = (zname, zcfg)
        cities = zcfg.get("cities") or zcfg.get("locations") or []
        match_candidates = [zname] + ([str(c) for c in cities] if isinstance(cities, list) else [])
        for cand in match_candidates:
            cand_norm = normalize_text(cand)
            if cand_norm and city_norm and (cand_norm == city_norm or cand_norm in city_norm or city_norm in cand_norm):
                matched_name = zname
                matched_cfg = zcfg
                break
        if matched_cfg is not None:
            break

    if matched_cfg is None and default_entry is not None:
        matched_name, matched_cfg = default_entry

    if matched_cfg is None:
        return None

    currency = str(matched_cfg.get("currency") or default_currency)
    period = str(matched_cfg.get("period") or default_period)
    sal_min = matched_cfg.get("min")
    sal_target = matched_cfg.get("target")
    sal_max = matched_cfg.get("max")

    if sal_target is None and sal_min is not None and sal_max is not None:
        sal_target = round((float(sal_min) + float(sal_max)) / 2)

    parts = []
    if currency:
        parts.append(currency)
    if sal_min is not None and sal_max is not None:
        parts.append(f"{sal_min:,}-{sal_max:,}" if isinstance(sal_min, (int, float)) and isinstance(sal_max, (int, float)) else f"{sal_min}-{sal_max}")
    elif sal_target is not None:
        parts.append(f"{sal_target:,}" if isinstance(sal_target, (int, float)) else str(sal_target))
    if period:
        parts.append(f"({period})")

    return {
        "zone": matched_name,
        "currency": currency,
        "period": period,
        "min": sal_min,
        "target": sal_target,
        "max": sal_max,
        "formatted": " ".join(parts).strip(),
    }


def extract_docx_text(path: Path) -> dict[str, Any]:
    """Pure stdlib .docx text and table extractor via zipfile + ElementTree."""
    paragraphs: list[str] = []
    tables: list[list[list[str]]] = []
    ordered_blocks: list[str] = []

    with zipfile.ZipFile(path, "r") as zf:
        names = set(zf.namelist())
        if "word/document.xml" not in names:
            raise ValueError("Invalid .docx archive: missing word/document.xml")

        xml_bytes = zf.read("word/document.xml")
        root = ET.fromstring(xml_bytes)
        body = root.find("w:body", DEFAULT_DOCX_NS)
        if body is None:
            body = root

        def _extract_paragraph_text(p_elem: ET.Element) -> str:
            chunks: list[str] = []
            for node in p_elem.iter():
                tag = node.tag.rsplit("}", 1)[-1]
                if tag == "t" and node.text:
                    chunks.append(node.text)
                elif tag == "tab":
                    chunks.append("\t")
                elif tag in {"br", "cr"}:
                    chunks.append("\n")
            return "".join(chunks).strip()

        for child in list(body):
            tag = child.tag.rsplit("}", 1)[-1]
            if tag == "p":
                text = _extract_paragraph_text(child)
                if text:
                    paragraphs.append(text)
                    ordered_blocks.append(text)
            elif tag == "tbl":
                table_rows: list[list[str]] = []
                for tr in child.findall(".//w:tr", DEFAULT_DOCX_NS):
                    row_cells: list[str] = []
                    for tc in tr.findall("./w:tc", DEFAULT_DOCX_NS):
                        cell_paras = [
                            _extract_paragraph_text(p)
                            for p in tc.findall(".//w:p", DEFAULT_DOCX_NS)
                        ]
                        cell_text = " ".join(p for p in cell_paras if p).strip()
                        row_cells.append(cell_text)
                    if any(row_cells):
                        table_rows.append(row_cells)
                        ordered_blocks.append(" | ".join(row_cells))
                if table_rows:
                    tables.append(table_rows)

    full_text = "\n".join(ordered_blocks)
    return {
        "paragraphs": paragraphs,
        "tables": tables,
        "text": full_text,
        "char_count": len(full_text),
        "word_count": len(full_text.split()),
    }


def cmd_ingest_doc(args: argparse.Namespace) -> int:
    file_path = Path(args.file).expanduser().resolve()
    if not file_path.exists():
        print(json.dumps({"ok": False, "error": f"File not found: {file_path}"}, indent=2, ensure_ascii=False))
        return 1

    suffix = file_path.suffix.lower()
    if suffix == ".docx":
        try:
            extracted = extract_docx_text(file_path)
        except Exception as exc:
            print(json.dumps({"ok": False, "error": f"Failed to parse .docx: {exc}"}, indent=2, ensure_ascii=False))
            return 1
        result = {
            "ok": True,
            "file": str(file_path),
            "format": "docx",
            "extraction_mode": "stdlib_docx_xml",
            **extracted,
        }
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    if suffix in {".txt", ".md", ".markdown", ".csv", ".json"}:
        text = file_path.read_text(encoding="utf-8-sig")
        paragraphs = [line.strip() for line in text.splitlines() if line.strip()]
        result = {
            "ok": True,
            "file": str(file_path),
            "format": suffix.lstrip("."),
            "extraction_mode": "stdlib_text",
            "paragraphs": paragraphs,
            "tables": [],
            "text": text,
            "char_count": len(text),
            "word_count": len(text.split()),
        }
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    if suffix == ".pdf":
        # Optional pypdf fallback if user happens to have it installed
        pypdf_error: str | None = None
        try:
            import pypdf  # type: ignore[import-not-found]

            reader = pypdf.PdfReader(str(file_path))
            pages = [page.extract_text() or "" for page in reader.pages]
            text = "\n\n".join(p.strip() for p in pages if p.strip())
            result = {
                "ok": True,
                "file": str(file_path),
                "format": "pdf",
                "extraction_mode": "pypdf",
                "page_count": len(reader.pages),
                "paragraphs": [line.strip() for line in text.splitlines() if line.strip()],
                "tables": [],
                "text": text,
                "char_count": len(text),
                "word_count": len(text.split()),
            }
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 0
        except ImportError:
            pass
        except Exception as exc:
            pypdf_error = str(exc)

        result = {
            "ok": True,
            "file": str(file_path),
            "format": "pdf",
            "extraction_mode": "multimodal_recommended",
            "text": "",
            "paragraphs": [],
            "tables": [],
            "char_count": 0,
            "word_count": 0,
            "guidance": (
                "PDF files can be read directly by multimodal AI agents using native file/document reading, "
                "or install optional 'pypdf' (pip install pypdf) for CLI text extraction. "
                "Alternatively, export the resume as .docx or .txt for zero-dependency extraction."
            ),
        }
        if pypdf_error:
            result["pypdf_warning"] = pypdf_error
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print(
        json.dumps(
            {
                "ok": False,
                "file": str(file_path),
                "error": f"Unsupported document format '{suffix}'. Supported: .docx, .txt, .md, .pdf.",
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 1


def load_queue_items(data_dir: Path) -> list[dict[str, Any]]:
    queue_path = data_dir / "human-review-queue.json"
    raw = load_json_safe(queue_path, [])
    if isinstance(raw, list):
        return [item for item in raw if isinstance(item, dict)]
    if isinstance(raw, dict) and isinstance(raw.get("items"), list):
        return [item for item in raw["items"] if isinstance(item, dict)]
    return []


def save_queue_items(data_dir: Path, items: list[dict[str, Any]]) -> None:
    queue_path = data_dir / "human-review-queue.json"
    atomic_write_json(queue_path, {"items": items})


def verify_documents(data_dir: Path, profile: dict[str, Any]) -> dict[str, Any]:
    active_cvs: list[dict[str, Any]] = []
    optional_docs: list[dict[str, Any]] = []
    missing_required: list[str] = []

    def _resolve_doc_path(raw_path: str) -> Path:
        p = Path(raw_path)
        return p if p.is_absolute() else (data_dir / p)

    # Check tracks for declared CV files
    tracks_obj = profile.get("tracks")
    if isinstance(tracks_obj, dict):
        for tid, tcfg in tracks_obj.items():
            if isinstance(tcfg, dict) and tcfg.get("cv_path"):
                resolved = _resolve_doc_path(str(tcfg["cv_path"]))
                exists = resolved.exists()
                active_cvs.append({"track": tid, "path": str(resolved), "exists": exists})
                if not exists:
                    missing_required.append(str(resolved))

    # Check manifest.json if present
    manifest_path = data_dir / "cvs" / "manifest.json"
    manifest = load_json_safe(manifest_path, {})
    entries = manifest.get("builds") if isinstance(manifest, dict) else None
    if isinstance(entries, list):
        seen_paths = {item["path"] for item in active_cvs}
        for entry in entries:
            if isinstance(entry, dict) and entry.get("path"):
                resolved = _resolve_doc_path(str(entry["path"]))
                if str(resolved) not in seen_paths:
                    active_cvs.append(
                        {
                            "track": entry.get("track") or "primary",
                            "path": str(resolved),
                            "exists": resolved.exists(),
                            "sha256": entry.get("sha256"),
                        }
                    )
                    seen_paths.add(str(resolved))

    # Optional documents (including photo_path): NEVER fail if absent
    docs_cfg = profile.get("documents") if isinstance(profile.get("documents"), dict) else {}
    photo_path = (
        profile.get("photo_path")
        or (profile.get("identity") or {}).get("photo_path")
        or docs_cfg.get("photo_path")
    )
    if photo_path:
        resolved = _resolve_doc_path(str(photo_path))
        optional_docs.append({"kind": "photo", "path": str(resolved), "exists": resolved.exists(), "optional": True})

    opt_list = docs_cfg.get("optional") if isinstance(docs_cfg.get("optional"), list) else []
    for item in opt_list:
        if isinstance(item, str) and item.strip():
            resolved = _resolve_doc_path(item.strip())
            optional_docs.append({"kind": "optional", "path": str(resolved), "exists": resolved.exists(), "optional": True})
        elif isinstance(item, dict) and item.get("path"):
            resolved = _resolve_doc_path(str(item["path"]))
            optional_docs.append(
                {
                    "kind": str(item.get("kind") or "optional"),
                    "path": str(resolved),
                    "exists": resolved.exists(),
                    "optional": True,
                }
            )

    return {
        "active_cvs": active_cvs,
        "optional_documents": optional_docs,
        "missing_required_cvs": missing_required,
        "ok": len(missing_required) == 0,
    }


def cmd_status(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    data_dir = Path(args.data_dir).resolve()
    profile = load_json_safe(data_dir / "profile.json", {})
    prefs = load_json_safe(data_dir / "preferences.json", {})
    locale_data = load_locale(root, prefs, profile)
    today = resolve_today(args.today, prefs, locale_data)
    today_date = dt.date.fromisoformat(today)
    week_start = (today_date - dt.timedelta(days=6)).isoformat()

    rows = read_tracker_rows(data_dir)
    max_per_company = get_max_roles_per_company(prefs)
    pace_caps = get_pace_caps(prefs)

    active_rows = [r for r in rows if is_active_row(r)]
    skipped_rows = [r for r in rows if get_row_status(r) in {"skipped", "skip"}]
    bounced_rows = [r for r in rows if get_row_status(r) in {"bounced", "bounce"}]
    interview_rows = [r for r in rows if "interview" in get_row_status(r)]
    offer_rows = [r for r in rows if "offer" in get_row_status(r)]

    today_active = [r for r in active_rows if get_row_date(r) == today]
    week_active = [r for r in active_rows if week_start <= get_row_date(r) <= today]

    by_company: dict[str, list[dict[str, str]]] = {}
    for row in active_rows:
        norm_co = normalize_company(get_row_company(row), prefs, locale_data)
        if norm_co:
            by_company.setdefault(norm_co, []).append(row)

    maxed_employers: list[dict[str, Any]] = []
    single_slot_employers: list[dict[str, Any]] = []
    for norm_co, comp_rows in sorted(by_company.items()):
        tracks = sorted({get_row_track(r) for r in comp_rows if get_row_track(r)})
        display_name = get_row_company(comp_rows[0])
        if len(comp_rows) >= max_per_company:
            maxed_employers.append(
                {
                    "company": display_name,
                    "normalized_company": norm_co,
                    "active_count": len(comp_rows),
                    "cap": max_per_company,
                    "tracks": tracks,
                }
            )
        elif len(comp_rows) == 1 and max_per_company >= 2:
            single_slot_employers.append(
                {
                    "company": display_name,
                    "normalized_company": norm_co,
                    "active_count": 1,
                    "remaining_slots": max_per_company - 1,
                    "locked_track": tracks[0] if tracks else None,
                }
            )

    queue_items = load_queue_items(data_dir)
    pending_queue = [q for q in queue_items if str(q.get("status", "pending")).lower() == "pending"]
    documents = verify_documents(data_dir, profile)

    dashboard_status: dict[str, Any] | None = None
    if args.dashboard_url:
        try:
            req = urllib.request.Request(args.dashboard_url, method="GET")
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                dashboard_status = {"url": args.dashboard_url, "reachable": True, "http_status": resp.status}
        except Exception as exc:
            dashboard_status = {"url": args.dashboard_url, "reachable": False, "error": str(exc)}

    result: dict[str, Any] = {
        "ok": True,
        "today": today,
        "tracks": get_profile_tracks(profile),
        "pace": {
            "today_count": len(today_active),
            "daily_soft_cap": pace_caps["daily_soft_cap"],
            "weekly_count": len(week_active),
            "weekly_soft_cap": pace_caps["weekly_soft_cap"],
            "over_daily_soft_cap": len(today_active) >= pace_caps["daily_soft_cap"],
        },
        "counts": {
            "total_rows": len(rows),
            "active_rows": len(active_rows),
            "skipped_rows": len(skipped_rows),
            "bounced_rows": len(bounced_rows),
            "interview_rows": len(interview_rows),
            "offer_rows": len(offer_rows),
        },
        "maxed_employers": maxed_employers,
        "single_slot_employers": single_slot_employers,
        "pending_review_queue": {
            "count": len(pending_queue),
            "items": pending_queue,
        },
        "documents": documents,
    }
    if dashboard_status is not None:
        result["dashboard"] = dashboard_status

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def run_preflight_check(
    root: Path,
    data_dir: Path,
    company: str,
    role: str,
    city: str,
    track: str | None = None,
    portal: str = "direct",
    today_arg: str | None = None,
) -> dict[str, Any]:
    profile = load_json_safe(data_dir / "profile.json", {})
    prefs = load_json_safe(data_dir / "preferences.json", {})
    locale_data = load_locale(root, prefs, profile)
    today = resolve_today(today_arg, prefs, locale_data)

    allowed_tracks = get_profile_tracks(profile)
    chosen_track = track.strip() if track else default_track_for_profile(profile)

    reasons: list[dict[str, Any]] = []
    advisories: list[dict[str, Any]] = []

    if chosen_track not in allowed_tracks:
        reasons.append(
            {
                "code": "invalid_track",
                "message": f"Track '{chosen_track}' is not defined in profile tracks: {allowed_tracks}",
            }
        )

    norm_company = normalize_company(company, prefs, locale_data)
    if not norm_company:
        reasons.append({"code": "missing_company", "message": "Company name is required."})
    if not normalize_text(role):
        reasons.append({"code": "missing_role", "message": "Role title is required."})

    rows = read_tracker_rows(data_dir)
    active_rows = [r for r in rows if is_active_row(r)]
    company_rows = [
        r for r in active_rows if normalize_company(get_row_company(r), prefs, locale_data) == norm_company
    ]

    # 1. Duplicate role check
    for existing in company_rows:
        existing_role = get_row_role(existing)
        sim = role_similarity(role, existing_role)
        if sim["duplicate"]:
            reasons.append(
                {
                    "code": "duplicate_role",
                    "message": (
                        f"Role '{role}' duplicates existing application '{existing_role}' at '{get_row_company(existing)}' "
                        f"(jaccard={sim['jaccard']}, overlap={sim['overlap']})."
                    ),
                    "existing_role": existing_role,
                    "similarity": sim,
                }
            )
            break

    # 2. Max roles per company cap
    max_per_company = get_max_roles_per_company(prefs)
    if norm_company and len(company_rows) >= max_per_company:
        reasons.append(
            {
                "code": "company_role_cap_reached",
                "message": (
                    f"Employer '{company}' already has {len(company_rows)} active application(s) "
                    f"(cap={max_per_company})."
                ),
                "active_count": len(company_rows),
                "cap": max_per_company,
            }
        )

    # 3. Same-company CV track lock
    if get_same_company_track_lock(prefs) and company_rows:
        existing_tracks = sorted({get_row_track(r) for r in company_rows if get_row_track(r)})
        if existing_tracks and chosen_track not in existing_tracks:
            reasons.append(
                {
                    "code": "same_company_track_mismatch",
                    "message": (
                        f"Employer '{company}' is locked to CV track '{existing_tracks[0]}'; "
                        f"requested track '{chosen_track}' conflicts."
                    ),
                    "locked_track": existing_tracks[0],
                    "requested_track": chosen_track,
                }
            )

    # 4. Soft pace advisories (non-blocking)
    pace_caps = get_pace_caps(prefs)
    today_active = [r for r in active_rows if get_row_date(r) == today]
    portal_norm = (portal or "direct").strip().lower()
    today_portal = [r for r in today_active if get_row_portal(r) == portal_norm]

    if len(today_active) >= pace_caps["daily_soft_cap"]:
        advisories.append(
            {
                "code": "daily_soft_cap_reached",
                "message": f"Today's active applications ({len(today_active)}) reached daily soft cap ({pace_caps['daily_soft_cap']}).",
            }
        )
    portal_cap_key = f"{portal_norm}_daily_cap"
    if portal_cap_key in pace_caps and len(today_portal) >= pace_caps[portal_cap_key]:
        advisories.append(
            {
                "code": f"{portal_norm}_daily_soft_cap_reached",
                "message": (
                    f"Today's {portal_norm} applications ({len(today_portal)}) reached soft cap "
                    f"({pace_caps[portal_cap_key]})."
                ),
            }
        )

    expected_salary = calculate_expected_salary(city, prefs, locale_data)
    allowed = len(reasons) == 0

    return {
        "ok": True,
        "allowed": allowed,
        "today": today,
        "company": company,
        "normalized_company": norm_company,
        "role": role,
        "city": city,
        "track": chosen_track,
        "allowed_tracks": allowed_tracks,
        "portal": portal_norm,
        "expected_salary": expected_salary,
        "existing_company_apps": len(company_rows),
        "reasons": reasons,
        "advisories": advisories,
        "pace": {
            "today_count": len(today_active),
            "daily_soft_cap": pace_caps["daily_soft_cap"],
            "portal_today_count": len(today_portal),
        },
    }


def cmd_preflight(args: argparse.Namespace) -> int:
    result = run_preflight_check(
        root=Path(args.root).resolve(),
        data_dir=Path(args.data_dir).resolve(),
        company=args.company,
        role=args.role,
        city=args.city,
        track=args.track,
        portal=args.portal,
        today_arg=args.today,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["allowed"] else 2


def load_learned_answers(data_dir: Path) -> list[dict[str, Any]]:
    raw = load_json_safe(data_dir / "learned-answers.json", [])
    if isinstance(raw, list):
        return [item for item in raw if isinstance(item, dict)]
    if isinstance(raw, dict):
        if isinstance(raw.get("answers"), list):
            return [item for item in raw["answers"] if isinstance(item, dict)]
        out: list[dict[str, Any]] = []
        for k, v in raw.items():
            if isinstance(v, dict):
                entry = dict(v)
                entry.setdefault("key", k)
                out.append(entry)
            elif isinstance(v, str):
                out.append({"key": k, "question": k, "answer": v, "keywords": []})
        return out
    return []


def cmd_profile(args: argparse.Namespace) -> int:
    data_dir = Path(args.data_dir).resolve()
    profile = load_json_safe(data_dir / "profile.json", {})
    learned = load_learned_answers(data_dir)
    result = {
        "ok": True,
        "profile": profile,
        "learned_answers": learned,
        "tracks": get_profile_tracks(profile),
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def cmd_qa(args: argparse.Namespace) -> int:
    data_dir = Path(args.data_dir).resolve()
    answers = load_learned_answers(data_dir)
    query_norm = normalize_text(args.query)
    query_tokens = tokenize(query_norm)

    scored: list[dict[str, Any]] = []
    for entry in answers:
        key_text = str(entry.get("key") or "")
        q_text = str(entry.get("question") or "")
        notes_text = str(entry.get("notes") or "")
        raw_kw = entry.get("keywords") or []
        kw_list = [str(k) for k in raw_kw] if isinstance(raw_kw, list) else [str(raw_kw)]

        key_norm = normalize_text(key_text)
        q_norm = normalize_text(q_text)
        combined_text = " ".join([key_text, q_text, " ".join(kw_list), notes_text])
        cand_tokens = tokenize(combined_text)

        if query_norm and (query_norm == key_norm or query_norm == q_norm):
            score = 1.0
            match_type = "exact"
        else:
            kw_norms = {normalize_text(k) for k in kw_list if normalize_text(k)}
            kw_hit = 1.0 if (query_norm and query_norm in kw_norms) else 0.0
            if query_tokens and cand_tokens:
                inter = len(query_tokens & cand_tokens)
                union = len(query_tokens | cand_tokens)
                jaccard = inter / union if union else 0.0
                overlap = inter / len(query_tokens)
            else:
                jaccard = 0.0
                overlap = 0.0

            seq_q = difflib.SequenceMatcher(None, query_norm, q_norm).ratio() if (query_norm and q_norm) else 0.0
            seq_k = difflib.SequenceMatcher(None, query_norm, key_norm).ratio() if (query_norm and key_norm) else 0.0
            seq_best = max(seq_q, seq_k)

            score = max(
                kw_hit * 0.95,
                0.55 * overlap + 0.25 * jaccard + 0.20 * seq_best,
                seq_best * 0.85,
            )
            match_type = "keyword" if kw_hit else ("token_fuzzy" if score > 0 else "none")

        if score > 0.05:
            scored.append(
                {
                    "score": round(min(score, 1.0), 4),
                    "match_type": match_type,
                    "key": key_text,
                    "question": q_text,
                    "answer": entry.get("answer", ""),
                    "notes": notes_text,
                    "keywords": kw_list,
                }
            )

    scored.sort(key=lambda item: (-item["score"], item["key"]))
    limit = max(1, int(args.limit))
    result = {
        "ok": True,
        "query": args.query,
        "total_answers": len(answers),
        "matches": scored[:limit],
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def validate_text_content(
    text: str,
    mode: str,
    profile: dict[str, Any],
    prefs: dict[str, Any],
) -> dict[str, Any]:
    violations: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    identity = profile.get("identity") if isinstance(profile.get("identity"), dict) else {}
    contact = profile.get("contact") if isinstance(profile.get("contact"), dict) else {}
    rules = prefs.get("text_validation") if isinstance(prefs.get("text_validation"), dict) else {}
    email_rules = prefs.get("email_policy") if isinstance(prefs.get("email_policy"), dict) else {}

    public_email = (
        email_rules.get("public_brand_email")
        or contact.get("public_brand_email")
        or identity.get("public_brand_email")
        or profile.get("public_brand_email")
        or ""
    ).strip()
    primary_email = (
        contact.get("email")
        or identity.get("email")
        or profile.get("email")
        or ""
    ).strip()

    reject_pub_on_direct = bool(
        email_rules.get(
            "reject_public_email_on_direct_apply",
            rules.get("reject_public_email_on_direct_apply", False),
        )
    )
    reject_priv_on_public = bool(
        email_rules.get(
            "reject_private_email_on_public",
            rules.get("reject_private_email_on_public", False),
        )
    )

    text_lower = text.lower()
    if mode == "direct" and public_email and reject_pub_on_direct:
        if public_email.lower() in text_lower:
            violations.append(
                {
                    "code": "public_email_on_direct_apply",
                    "message": f"Public brand email '{public_email}' is not allowed in direct application text.",
                }
            )
    if mode == "public" and primary_email and reject_priv_on_public:
        if primary_email.lower() in text_lower:
            violations.append(
                {
                    "code": "private_email_on_public_text",
                    "message": f"Private email '{primary_email}' is not allowed in public-facing text.",
                }
            )

    forbidden_substrings = rules.get("forbidden_substrings") or prefs.get("forbidden_substrings") or []
    if isinstance(forbidden_substrings, list):
        for sub in forbidden_substrings:
            sub_str = str(sub)
            if sub_str and sub_str.lower() in text_lower:
                violations.append(
                    {
                        "code": "forbidden_substring",
                        "message": f"Forbidden substring found: '{sub_str}'",
                        "match": sub_str,
                    }
                )

    forbidden_regexes = rules.get("forbidden_regexes") or prefs.get("forbidden_regexes") or []
    if isinstance(forbidden_regexes, list):
        for pattern in forbidden_regexes:
            pat_str = str(pattern)
            if not pat_str:
                continue
            try:
                match = re.search(pat_str, text, flags=re.IGNORECASE)
            except re.error as exc:
                warnings.append({"code": "invalid_forbidden_regex", "pattern": pat_str, "message": str(exc)})
                continue
            if match:
                violations.append(
                    {
                        "code": "forbidden_regex",
                        "message": f"Forbidden pattern '{pat_str}' matched '{match.group(0)}'",
                        "pattern": pat_str,
                        "match": match.group(0),
                    }
                )

    # Clean typography & unresolved placeholder checks
    for pat in PLACEHOLDER_PATTERNS:
        m = pat.search(text)
        if m:
            violations.append(
                {
                    "code": "unresolved_placeholder",
                    "message": f"Unresolved template placeholder detected: '{m.group(0)}'",
                    "match": m.group(0),
                }
            )

    if "\ufffd" in text or "\x00" in text:
        violations.append(
            {
                "code": "corrupted_character",
                "message": "Text contains NUL or Unicode replacement characters.",
            }
        )

    if re.search(r"[^\n]  +[^\n]", text):
        warnings.append(
            {
                "code": "double_spaces",
                "message": "Text contains consecutive spaces that may look untidy in forms.",
            }
        )

    return {
        "ok": True,
        "valid": len(violations) == 0,
        "mode": mode,
        "violations": violations,
        "warnings": warnings,
    }


def cmd_validate_text(args: argparse.Namespace) -> int:
    data_dir = Path(args.data_dir).resolve()
    profile = load_json_safe(data_dir / "profile.json", {})
    prefs = load_json_safe(data_dir / "preferences.json", {})

    if args.file:
        text = Path(args.file).read_text(encoding="utf-8-sig")
    elif args.text is not None:
        text = args.text
    else:
        print(json.dumps({"ok": False, "error": "Provide either --text or --file."}, indent=2))
        return 1

    result = validate_text_content(text, args.mode, profile, prefs)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["valid"] else 2


def cmd_log(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    data_dir = Path(args.data_dir).resolve()
    payload_path = Path(args.json_file).resolve()
    if not payload_path.exists():
        print(json.dumps({"ok": False, "error": f"Payload file not found: {payload_path}"}, indent=2))
        return 1

    payload = load_json_safe(payload_path, {})
    if not isinstance(payload, dict):
        print(json.dumps({"ok": False, "error": "Payload must be a JSON object."}, indent=2))
        return 1

    profile = load_json_safe(data_dir / "profile.json", {})
    prefs = load_json_safe(data_dir / "preferences.json", {})
    locale_data = load_locale(root, prefs, profile)

    company = str(payload.get("company") or "").strip()
    role = str(payload.get("role") or "").strip()
    city = str(payload.get("city") or "").strip()
    portal = str(payload.get("portal") or "direct").strip().lower()
    status = str(payload.get("status") or "applied").strip().lower()
    track = str(payload.get("track") or default_track_for_profile(profile)).strip()
    applied_date = resolve_today(payload.get("date"), prefs, locale_data)

    if not company or not role:
        print(json.dumps({"ok": False, "error": "Payload requires non-empty 'company' and 'role'."}, indent=2))
        return 2

    skip_preflight = bool(payload.get("skip_preflight", False)) or (status in INACTIVE_STATUSES)
    preflight_result: dict[str, Any] | None = None
    if not skip_preflight:
        preflight_result = run_preflight_check(
            root=root,
            data_dir=data_dir,
            company=company,
            role=role,
            city=city,
            track=track,
            portal=portal,
            today_arg=applied_date,
        )
        if not preflight_result["allowed"]:
            print(
                json.dumps(
                    {
                        "ok": False,
                        "logged": False,
                        "error": "Preflight gate blocked logging this application.",
                        "preflight": preflight_result,
                    },
                    indent=2,
                    ensure_ascii=False,
                )
            )
            return 2

    # Validate cover letter / notes if present
    text_to_check = "\n".join(
        str(payload.get(k) or "") for k in ("cover_letter_text", "message_text") if payload.get(k)
    ).strip()
    if text_to_check:
        mode = "direct" if portal in {"direct", "company", "ats", "email"} else "public"
        validation = validate_text_content(text_to_check, mode, profile, prefs)
        if not validation["valid"]:
            print(
                json.dumps(
                    {
                        "ok": False,
                        "logged": False,
                        "error": "Text validation failed for application message.",
                        "validation": validation,
                    },
                    indent=2,
                    ensure_ascii=False,
                )
            )
            return 2

    followup_days = int(
        payload.get(
            "followup_days",
            (prefs.get("application_rules") or {}).get("followup_days", prefs.get("followup_days", 7)),
        )
    )
    followup_date = str(payload.get("followup_date") or "").strip()
    if not followup_date and status not in INACTIVE_STATUSES:
        followup_date = (dt.date.fromisoformat(applied_date) + dt.timedelta(days=followup_days)).isoformat()

    norm_company = normalize_company(company, prefs, locale_data)
    expected_salary = payload.get("expected_salary")
    if not expected_salary and preflight_result and preflight_result.get("expected_salary"):
        expected_salary = preflight_result["expected_salary"].get("formatted", "")
    elif isinstance(expected_salary, dict):
        expected_salary = expected_salary.get("formatted", "")

    now_utc = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    app_id = str(payload.get("id") or "").strip()
    if not app_id:
        digest = hashlib.sha256(f"{applied_date}|{norm_company}|{normalize_text(role)}|{now_utc}".encode("utf-8")).hexdigest()[:8]
        app_id = f"app-{applied_date.replace('-', '')}-{digest}"

    tracker_path = data_dir / "tracker.csv"
    existing_rows: list[dict[str, str]] = []
    fieldnames = list(DEFAULT_TRACKER_COLUMNS)
    if tracker_path.exists():
        raw_csv = tracker_path.read_text(encoding="utf-8-sig")
        if raw_csv.strip():
            reader = csv.DictReader(io.StringIO(raw_csv))
            if reader.fieldnames:
                fieldnames = [f.strip() for f in reader.fieldnames if f]
                for col in DEFAULT_TRACKER_COLUMNS:
                    if col not in fieldnames:
                        fieldnames.append(col)
            for r in reader:
                cleaned = {str(k).strip(): (v if isinstance(v, str) else "") for k, v in r.items() if k is not None}
                if any(v.strip() for v in cleaned.values()):
                    existing_rows.append(cleaned)

    new_row = {
        "id": app_id,
        "date": applied_date,
        "company": company,
        "normalized_company": norm_company,
        "role": role,
        "city": city,
        "track": track,
        "portal": portal,
        "status": status,
        "expected_salary": str(expected_salary or ""),
        "followup_date": followup_date,
        "url": str(payload.get("url") or ""),
        "cv_file": str(payload.get("cv_file") or ""),
        "notes": str(payload.get("notes") or ""),
    }
    existing_rows.append(new_row)

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for row in existing_rows:
        writer.writerow({k: row.get(k, "") for k in fieldnames})
    atomic_write_text(tracker_path, buf.getvalue())

    # Atomic JSONL append via read-existing + append + atomic replace
    jsonl_path = data_dir / "application-details.jsonl"
    existing_jsonl = jsonl_path.read_text(encoding="utf-8-sig") if jsonl_path.exists() else ""
    detail_record = {
        "id": app_id,
        "logged_at": now_utc,
        "date": applied_date,
        "company": company,
        "normalized_company": norm_company,
        "role": role,
        "city": city,
        "track": track,
        "portal": portal,
        "status": status,
        "expected_salary": expected_salary or "",
        "followup_date": followup_date,
        "url": str(payload.get("url") or ""),
        "cv_file": str(payload.get("cv_file") or ""),
        "cover_letter_file": str(payload.get("cover_letter_file") or ""),
        "notes": str(payload.get("notes") or ""),
        "details": payload.get("details") if isinstance(payload.get("details"), dict) else {},
    }
    new_line = json.dumps(detail_record, ensure_ascii=False)
    updated_jsonl = (existing_jsonl.rstrip("\n") + "\n" + new_line + "\n") if existing_jsonl.strip() else (new_line + "\n")
    atomic_write_text(jsonl_path, updated_jsonl)

    print(
        json.dumps(
            {
                "ok": True,
                "logged": True,
                "id": app_id,
                "tracker_path": str(tracker_path),
                "details_path": str(jsonl_path),
                "row": new_row,
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


def cmd_learn(args: argparse.Namespace) -> int:
    data_dir = Path(args.data_dir).resolve()
    answers = load_learned_answers(data_dir)
    key_norm = normalize_text(args.key)
    now_utc = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    keywords = [k.strip() for k in (args.keywords or "").split(",") if k.strip()]

    updated = False
    target_entry: dict[str, Any] = {
        "key": args.key.strip(),
        "question": args.question.strip(),
        "answer": args.answer.strip(),
        "notes": (args.notes or "").strip(),
        "keywords": keywords,
        "updated_at": now_utc,
    }

    for idx, entry in enumerate(answers):
        if normalize_text(entry.get("key")) == key_norm:
            if not keywords and isinstance(entry.get("keywords"), list):
                target_entry["keywords"] = entry["keywords"]
            if not args.notes and entry.get("notes"):
                target_entry["notes"] = entry["notes"]
            answers[idx] = target_entry
            updated = True
            break

    if not updated:
        answers.append(target_entry)

    atomic_write_json(data_dir / "learned-answers.json", {"answers": answers})
    print(
        json.dumps(
            {
                "ok": True,
                "action": "updated" if updated else "inserted",
                "entry": target_entry,
                "total_answers": len(answers),
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


def cmd_queue_add(args: argparse.Namespace) -> int:
    data_dir = Path(args.data_dir).resolve()
    items = load_queue_items(data_dir)

    co_norm = normalize_text(args.company)
    role_norm = normalize_text(args.role)
    reason_norm = normalize_text(args.reason)

    for existing in items:
        if str(existing.get("status", "pending")).lower() != "pending":
            continue
        if (
            normalize_text(existing.get("company")) == co_norm
            and normalize_text(existing.get("role")) == role_norm
            and normalize_text(existing.get("reason")) == reason_norm
        ):
            print(
                json.dumps(
                    {
                        "ok": True,
                        "action": "duplicate_existing",
                        "item": existing,
                    },
                    indent=2,
                    ensure_ascii=False,
                )
            )
            return 0

    now_utc = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    item_id = f"q-{len(items) + 1:04d}"
    existing_ids = {str(i.get("id")) for i in items}
    counter = len(items) + 1
    while item_id in existing_ids:
        counter += 1
        item_id = f"q-{counter:04d}"

    new_item = {
        "id": item_id,
        "status": "pending",
        "company": args.company.strip(),
        "role": args.role.strip(),
        "reason": args.reason.strip(),
        "url": (args.url or "").strip(),
        "portal": (args.portal or "").strip(),
        "priority": (args.priority or "normal").strip().lower(),
        "notes": (args.notes or "").strip(),
        "created_at": now_utc,
        "resolved_at": None,
        "resolution": None,
    }
    items.append(new_item)
    save_queue_items(data_dir, items)
    print(json.dumps({"ok": True, "action": "added", "item": new_item}, indent=2, ensure_ascii=False))
    return 0


def cmd_queue_list(args: argparse.Namespace) -> int:
    data_dir = Path(args.data_dir).resolve()
    items = load_queue_items(data_dir)
    status_filter = (args.status or "pending").strip().lower()
    if status_filter == "all":
        filtered = items
    else:
        filtered = [i for i in items if str(i.get("status", "pending")).lower() == status_filter]

    print(
        json.dumps(
            {
                "ok": True,
                "status_filter": status_filter,
                "count": len(filtered),
                "total": len(items),
                "items": filtered,
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


def cmd_queue_resolve(args: argparse.Namespace) -> int:
    data_dir = Path(args.data_dir).resolve()
    items = load_queue_items(data_dir)
    target_id = args.id.strip()
    now_utc = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    for item in items:
        if str(item.get("id")) == target_id:
            item["status"] = (args.status or "resolved").strip().lower()
            item["resolved_at"] = now_utc
            item["resolution"] = (args.resolution or "").strip()
            save_queue_items(data_dir, items)
            print(json.dumps({"ok": True, "action": "resolved", "item": item}, indent=2, ensure_ascii=False))
            return 0

    print(json.dumps({"ok": False, "error": f"Queue item not found: {target_id}"}, indent=2, ensure_ascii=False))
    return 1


def build_parser() -> argparse.ArgumentParser:
    default_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Generalized 100% stdlib career operations CLI.")
    parser.add_argument("--root", default=str(default_root), help="Repository root directory.")
    parser.add_argument("--data-dir", default=None, help="Private data directory (defaults to <root>/private).")

    sub = parser.add_subparsers(dest="command", required=True)

    p_ingest = sub.add_parser("ingest-doc", help="Extract text from .docx, .txt, .md, or advise on .pdf.")
    p_ingest.add_argument("--file", required=True, help="Path to resume or document.")
    p_ingest.set_defaults(func=cmd_ingest_doc)

    p_status = sub.add_parser("status", help="Summarize tracker, pace, employers, review queue, and docs.")
    p_status.add_argument("--today", default=None, help="Override today's date (YYYY-MM-DD).")
    p_status.add_argument("--dashboard-url", default=None, help="Optional dashboard URL to probe.")
    p_status.set_defaults(func=cmd_status)

    p_pre = sub.add_parser("preflight", help="Fail-closed pre-application gate.")
    p_pre.add_argument("--company", required=True)
    p_pre.add_argument("--role", required=True)
    p_pre.add_argument("--city", default="")
    p_pre.add_argument("--track", default=None)
    p_pre.add_argument("--portal", default="direct")
    p_pre.add_argument("--today", default=None)
    p_pre.set_defaults(func=cmd_preflight)

    p_prof = sub.add_parser("profile", help="Print merged profile.json + learned-answers.json.")
    p_prof.set_defaults(func=cmd_profile)

    p_qa = sub.add_parser("qa", help="Hybrid exact + token + fuzzy lookup over learned-answers.json.")
    p_qa.add_argument("--query", required=True)
    p_qa.add_argument("--limit", type=int, default=5)
    p_qa.set_defaults(func=cmd_qa)

    p_val = sub.add_parser("validate-text", help="Validate outreach/application text against rules.")
    p_val.add_argument("--text", default=None)
    p_val.add_argument("--file", default=None)
    p_val.add_argument("--mode", choices=["direct", "public"], default="direct")
    p_val.set_defaults(func=cmd_validate_text)

    p_log = sub.add_parser("log", help="Fail-closed atomic application logger (CSV + JSONL).")
    p_log.add_argument("--json-file", required=True)
    p_log.set_defaults(func=cmd_log)

    p_learn = sub.add_parser("learn", help="Idempotent upsert into learned-answers.json.")
    p_learn.add_argument("--key", required=True)
    p_learn.add_argument("--question", required=True)
    p_learn.add_argument("--answer", required=True)
    p_learn.add_argument("--notes", default="")
    p_learn.add_argument("--keywords", default="")
    p_learn.set_defaults(func=cmd_learn)

    p_qadd = sub.add_parser("queue-add", help="Add an item to human-review-queue.json.")
    p_qadd.add_argument("--company", required=True)
    p_qadd.add_argument("--role", required=True)
    p_qadd.add_argument("--reason", required=True)
    p_qadd.add_argument("--url", default="")
    p_qadd.add_argument("--portal", default="")
    p_qadd.add_argument("--notes", default="")
    p_qadd.add_argument("--priority", default="normal", choices=["low", "normal", "high"])
    p_qadd.set_defaults(func=cmd_queue_add)

    p_qlist = sub.add_parser("queue-list", help="List items in human-review-queue.json.")
    p_qlist.add_argument("--status", default="pending", choices=["pending", "resolved", "dismissed", "all"])
    p_qlist.set_defaults(func=cmd_queue_list)

    p_qres = sub.add_parser("queue-resolve", help="Resolve an item in human-review-queue.json.")
    p_qres.add_argument("--id", required=True)
    p_qres.add_argument("--resolution", default="")
    p_qres.add_argument("--status", default="resolved", choices=["resolved", "dismissed"])
    p_qres.set_defaults(func=cmd_queue_resolve)

    return parser


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.data_dir:
        args.data_dir = str(Path(args.root).resolve() / "private")
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
