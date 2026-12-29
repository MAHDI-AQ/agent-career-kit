#!/usr/bin/env python3
"""Zero-install 100% Python stdlib CV builder (HTML -> Edge/Chrome PDF, DOCX, optional RenderCV).

Supports all professions, optional photos, LTR and RTL (Arabic/Hebrew/Persian/Urdu),
A4 and Letter paper, 5 print-grade CSS themes, binary PDF QA, and manifest tracking.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import career_ops as co  # noqa: E402

THEMES = (
    "classic-executive",
    "modern-corporate",
    "editorial-creative",
    "technical-compact",
    "academic-full",
)

RTL_LANGS = {"ar", "he", "fa", "ur"}

SECTION_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "summary": "Professional Summary",
        "licenses": "Licenses & Certifications",
        "experience": "Professional Experience",
        "education": "Education",
        "skills": "Core Competencies & Skills",
        "projects": "Selected Projects & Initiatives",
        "publications": "Publications & Presentations",
        "languages": "Languages",
        "awards": "Honors & Affiliations",
    },
    "ar": {
        "summary": "الملخص المهني",
        "licenses": "التراخيص والشهادات المهنية",
        "experience": "الخبرات العملية",
        "education": "التعليم",
        "skills": "المهارات والكفاءات",
        "projects": "المشاريع والمبادرات المختارة",
        "publications": "الأبحاث والمنشورات",
        "languages": "اللغات",
        "awards": "الجوائز والعضويات المهنية",
    },
}

DEFAULT_SECTION_ORDER = [
    "summary",
    "licenses",
    "experience",
    "education",
    "skills",
    "projects",
    "publications",
    "languages",
    "awards",
]


def find_browser() -> str | None:
    """Cross-platform discovery for pre-installed Edge/Chrome/Chromium."""
    env_path = os.environ.get("CHROME_PATH") or os.environ.get("EDGE_PATH")
    if env_path and Path(env_path).exists():
        return env_path

    candidates: list[str] = []
    if sys.platform == "win32":
        prog_files = os.environ.get("ProgramFiles", r"C:\Program Files")
        prog_files_x86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
        local_app = os.environ.get("LOCALAPPDATA", "")
        candidates.extend(
            [
                str(Path(prog_files_x86) / "Microsoft" / "Edge" / "Application" / "msedge.exe"),
                str(Path(prog_files) / "Microsoft" / "Edge" / "Application" / "msedge.exe"),
                str(Path(prog_files) / "Google" / "Chrome" / "Application" / "chrome.exe"),
                str(Path(prog_files_x86) / "Google" / "Chrome" / "Application" / "chrome.exe"),
            ]
        )
        if local_app:
            candidates.extend(
                [
                    str(Path(local_app) / "Google" / "Chrome" / "Application" / "chrome.exe"),
                    str(Path(local_app) / "Microsoft" / "Edge" / "Application" / "msedge.exe"),
                ]
            )
    elif sys.platform == "darwin":
        candidates.extend(
            [
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                "/Applications/Chromium.app/Contents/MacOS/Chromium",
            ]
        )
    else:
        for name in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "microsoft-edge"):
            found = shutil.which(name)
            if found:
                return found

    for cand in candidates:
        if Path(cand).exists():
            return cand

    for name in ("msedge", "chrome", "google-chrome", "chromium"):
        found = shutil.which(name)
        if found:
            return found
    return None


def _pick_localized(value: Any, lang: str) -> Any:
    if isinstance(value, dict) and (lang in value or "en" in value):
        return value.get(lang) or value.get("en") or next(iter(value.values()), "")
    return value


def _extract_identity(profile: dict[str, Any], lang: str) -> dict[str, Any]:
    ident = profile.get("identity") if isinstance(profile.get("identity"), dict) else {}
    contact = profile.get("contact") if isinstance(profile.get("contact"), dict) else {}

    full_name = _pick_localized(
        ident.get("full_name") or ident.get("name") or profile.get("full_name") or profile.get("name") or "",
        lang,
    )
    headline = _pick_localized(
        ident.get("headline") or profile.get("headline") or "",
        lang,
    )
    email = contact.get("email") or ident.get("email") or profile.get("email") or ""
    phone = contact.get("phone") or ident.get("phone") or profile.get("phone") or ""
    location = _pick_localized(
        contact.get("location") or ident.get("location") or profile.get("location") or "",
        lang,
    )

    links: list[dict[str, str]] = []
    raw_links = contact.get("links") or ident.get("links") or profile.get("links") or []
    if isinstance(raw_links, dict):
        for label, url in raw_links.items():
            if url:
                links.append({"label": str(label), "url": str(url)})
    elif isinstance(raw_links, list):
        for item in raw_links:
            if isinstance(item, dict) and item.get("url"):
                links.append({"label": str(item.get("label") or item["url"]), "url": str(item["url"])})
            elif isinstance(item, str) and item.strip():
                links.append({"label": item.strip(), "url": item.strip()})

    # Optional individual link fields (never required!)
    for field, label in (("linkedin", "LinkedIn"), ("portfolio", "Portfolio"), ("website", "Website"), ("github", "GitHub")):
        val = contact.get(field) or ident.get(field) or profile.get(field)
        if val and not any(l["url"] == str(val) for l in links):
            links.append({"label": label, "url": str(val)})

    photo_path = (
        ident.get("photo_path")
        or profile.get("photo_path")
        or (profile.get("documents") or {}).get("photo_path")
        or ""
    )

    return {
        "full_name": str(full_name).strip(),
        "headline": str(headline).strip(),
        "email": str(email).strip(),
        "phone": str(phone).strip(),
        "location": str(location).strip(),
        "links": links,
        "photo_path": str(photo_path).strip(),
    }


def merge_cv_data(
    profile: dict[str, Any],
    track: str | None,
    tailor: dict[str, Any] | None,
    lang: str,
) -> dict[str, Any]:
    ident = _extract_identity(profile, lang)
    tracks = profile.get("tracks") if isinstance(profile.get("tracks"), dict) else {}
    chosen_track = track or co.default_track_for_profile(profile)
    track_cfg = tracks.get(chosen_track) if isinstance(tracks.get(chosen_track), dict) else {}
    tailor_cfg = tailor if isinstance(tailor, dict) else {}

    headline = str(
        _pick_localized(
            tailor_cfg.get("headline") or track_cfg.get("headline") or ident["headline"],
            lang,
        )
        or ""
    ).strip()

    summary = str(
        _pick_localized(
            tailor_cfg.get("summary") or track_cfg.get("summary") or profile.get("summary") or "",
            lang,
        )
        or ""
    ).strip()

    experience = list(
        profile.get("experience")
        or profile.get("experiences")
        or profile.get("work_history")
        or []
    )
    selected_ids = tailor_cfg.get("selected_experience_ids") or track_cfg.get("selected_experience_ids")
    if isinstance(selected_ids, list) and selected_ids:
        sel_set = {str(x) for x in selected_ids}
        filtered = [e for e in experience if isinstance(e, dict) and str(e.get("id") or "") in sel_set]
        if filtered:
            experience = filtered

    custom_bullets = tailor_cfg.get("custom_bullets") if isinstance(tailor_cfg.get("custom_bullets"), dict) else {}
    normalized_exp: list[dict[str, Any]] = []
    for entry in experience:
        if not isinstance(entry, dict):
            continue
        item = dict(entry)
        if not item.get("organization"):
            item["organization"] = item.get("employer") or item.get("company") or ""
        if not item.get("bullets") and item.get("highlights"):
            item["bullets"] = item["highlights"]
        eid = str(item.get("id") or "")
        if eid and eid in custom_bullets and isinstance(custom_bullets[eid], list):
            item["bullets"] = custom_bullets[eid]
        normalized_exp.append(item)

    skills = (
        tailor_cfg.get("skills")
        or track_cfg.get("skills")
        or profile.get("skills")
        or profile.get("technical_skills")
        or profile.get("clinical_skills")
        or profile.get("core_skills")
        or []
    )
    licenses = profile.get("licenses") or profile.get("certifications") or profile.get("credentials") or []
    education = profile.get("education") or []
    projects = (
        tailor_cfg.get("projects")
        or track_cfg.get("projects")
        or profile.get("projects")
        or profile.get("selected_projects")
        or []
    )
    publications = profile.get("publications") or []
    languages = profile.get("languages") or []
    awards = profile.get("awards") or profile.get("affiliations") or []

    include_photo = tailor_cfg.get("include_photo", track_cfg.get("include_photo", bool(ident["photo_path"])))
    photo_path = ident["photo_path"] if include_photo else ""

    section_order = (
        tailor_cfg.get("section_order")
        or track_cfg.get("section_order")
        or profile.get("section_order")
        or list(DEFAULT_SECTION_ORDER)
    )
    custom_labels = {}
    base_labels = SECTION_LABELS.get(lang, SECTION_LABELS["en"])
    custom_labels.update(base_labels)
    if isinstance(profile.get("section_labels"), dict):
        custom_labels.update({str(k): str(v) for k, v in profile["section_labels"].items()})
    if isinstance(tailor_cfg.get("section_labels"), dict):
        custom_labels.update({str(k): str(v) for k, v in tailor_cfg["section_labels"].items()})

    return {
        "track": chosen_track,
        "lang": lang,
        "dir": "rtl" if lang.lower().split("-")[0] in RTL_LANGS else "ltr",
        "full_name": ident["full_name"],
        "headline": headline,
        "email": ident["email"],
        "phone": ident["phone"],
        "location": ident["location"],
        "links": ident["links"],
        "photo_path": photo_path,
        "summary": summary,
        "licenses": licenses,
        "experience": normalized_exp,
        "education": education,
        "skills": skills,
        "projects": projects,
        "publications": publications,
        "languages": languages,
        "awards": awards,
        "section_order": section_order,
        "section_labels": custom_labels,
    }


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def _format_dates(entry: dict[str, Any]) -> str:
    start = str(entry.get("start") or entry.get("start_date") or "").strip()
    end = str(entry.get("end") or entry.get("end_date") or "").strip()
    dates = str(entry.get("dates") or entry.get("date") or entry.get("graduation_year") or "").strip()
    if dates:
        return dates
    if start and end:
        return f"{start} - {end}"
    return start or end


def render_cv_html(
    cv: dict[str, Any],
    *,
    root: Path,
    data_dir: Path,
    theme: str,
    paper: str,
    target_pages: str,
) -> str:
    template_dir = root / "templates" / "cv"
    base_html = (template_dir / "base.html").read_text(encoding="utf-8")
    css_path = template_dir / f"{theme}.css"
    if not css_path.exists():
        raise ValueError(f"Unknown CV theme '{theme}'. Available: {', '.join(THEMES)}")
    theme_css = css_path.read_text(encoding="utf-8")

    paper_clean = "Letter" if paper.lower() == "letter" else "A4"
    max_width = "215.9mm" if paper_clean == "Letter" else "210mm"
    margin = "11mm 13mm" if target_pages == "1" else "14mm 15mm"

    headline_html = f'<p class="cv-headline">{_esc(cv["headline"])}</p>' if cv["headline"] else ""

    contact_items: list[str] = []
    if cv["location"]:
        contact_items.append(f'<li>{_esc(cv["location"])}</li>')
    if cv["phone"]:
        contact_items.append(f'<li>{_esc(cv["phone"])}</li>')
    if cv["email"]:
        contact_items.append(f'<li><a href="mailto:{_esc(cv["email"])}">{_esc(cv["email"])}</a></li>')
    for link in cv["links"]:
        url = str(link.get("url") or "")
        label = str(link.get("label") or url)
        if url:
            href = url if re.match(r"^https?://", url, re.IGNORECASE) else f"https://{url}"
            contact_items.append(f'<li><a href="{_esc(href)}">{_esc(label)}</a></li>')
    contact_html = f'<ul class="cv-contact">{"".join(contact_items)}</ul>' if contact_items else ""

    photo_html = ""
    if cv["photo_path"]:
        p = Path(cv["photo_path"])
        resolved = p if p.is_absolute() else (data_dir / p)
        if resolved.exists():
            photo_html = f'<img class="cv-photo" src="{_esc(resolved.as_uri())}" alt="{_esc(cv["full_name"])}">'

    lang = cv["lang"]
    labels = cv["section_labels"]
    sections_rendered: list[str] = []

    for sec in cv["section_order"]:
        sec_key = str(sec)
        sec_title = _esc(labels.get(sec_key, sec_key.replace("_", " ").title()))

        if sec_key == "summary" and cv["summary"]:
            sections_rendered.append(
                f'<section class="cv-section"><h2 class="cv-section-title">{sec_title}</h2>'
                f'<p class="cv-summary">{_esc(cv["summary"])}</p></section>'
            )

        elif sec_key == "licenses" and cv["licenses"]:
            lis: list[str] = []
            for item in cv["licenses"]:
                if isinstance(item, str):
                    lis.append(f"<li>{_esc(item)}</li>")
                elif isinstance(item, dict):
                    name = _pick_localized(item.get("name") or item.get("title") or "", lang)
                    issuer = _pick_localized(item.get("issuer") or item.get("authority") or "", lang)
                    lic_no = item.get("license_number") or item.get("id") or ""
                    date_str = _format_dates(item) or str(item.get("expires") or "")
                    parts = [f"<strong>{_esc(name)}</strong>"] if name else []
                    if issuer:
                        parts.append(_esc(issuer))
                    if lic_no:
                        parts.append(f"#{_esc(lic_no)}")
                    if date_str:
                        parts.append(f"({_esc(date_str)})")
                    if parts:
                        lis.append(f"<li>{' — '.join(parts[:2])}{' ' + ' '.join(parts[2:]) if len(parts) > 2 else ''}</li>")
            if lis:
                sections_rendered.append(
                    f'<section class="cv-section"><h2 class="cv-section-title">{sec_title}</h2>'
                    f'<ul class="cv-inline-list">{"".join(lis)}</ul></section>'
                )

        elif sec_key == "experience" and cv["experience"]:
            articles: list[str] = []
            for item in cv["experience"]:
                title = _pick_localized(item.get("title") or item.get("role") or "", lang)
                org = _pick_localized(item.get("company") or item.get("organization") or item.get("employer") or "", lang)
                loc = _pick_localized(item.get("location") or "", lang)
                dates = _format_dates(item)
                bullets = _pick_localized(item.get("bullets") or item.get("highlights") or [], lang) or []
                bullet_html = ""
                if isinstance(bullets, list) and bullets:
                    li_str = "".join(f"<li>{_esc(_pick_localized(b, lang))}</li>" for b in bullets if b)
                    bullet_html = f'<ul class="cv-entry-bullets">{li_str}</ul>'
                org_span = f' <span class="cv-entry-org">· {_esc(org)}</span>' if org else ""
                sub_html = f'<p class="cv-entry-sub">{_esc(loc)}</p>' if loc else ""
                articles.append(
                    f'<article class="cv-entry">'
                    f'<div class="cv-entry-head"><h3 class="cv-entry-title">{_esc(title)}{org_span}</h3>'
                    f'<span class="cv-entry-meta">{_esc(dates)}</span></div>'
                    f'{sub_html}{bullet_html}</article>'
                )
            if articles:
                sections_rendered.append(
                    f'<section class="cv-section"><h2 class="cv-section-title">{sec_title}</h2>'
                    f'{"".join(articles)}</section>'
                )

        elif sec_key == "education" and cv["education"]:
            articles = []
            for item in cv["education"]:
                if isinstance(item, str):
                    articles.append(f'<article class="cv-entry"><p class="cv-summary">{_esc(item)}</p></article>')
                    continue
                if not isinstance(item, dict):
                    continue
                degree = _pick_localized(item.get("degree") or item.get("program") or "", lang)
                school = _pick_localized(item.get("institution") or item.get("school") or "", lang)
                dates = _format_dates(item) or str(item.get("year") or "")
                details = _pick_localized(item.get("details") or item.get("honors") or "", lang)
                org_span = f' <span class="cv-entry-org">· {_esc(school)}</span>' if school else ""
                sub_html = f'<p class="cv-entry-sub">{_esc(details)}</p>' if details else ""
                articles.append(
                    f'<article class="cv-entry">'
                    f'<div class="cv-entry-head"><h3 class="cv-entry-title">{_esc(degree)}{org_span}</h3>'
                    f'<span class="cv-entry-meta">{_esc(dates)}</span></div>'
                    f'{sub_html}</article>'
                )
            if articles:
                sections_rendered.append(
                    f'<section class="cv-section"><h2 class="cv-section-title">{sec_title}</h2>'
                    f'{"".join(articles)}</section>'
                )

        elif sec_key == "skills" and cv["skills"]:
            rows: list[str] = []
            skills_val = cv["skills"]
            if isinstance(skills_val, dict):
                for cat, items in skills_val.items():
                    vals = ", ".join(str(x) for x in items) if isinstance(items, list) else str(items)
                    rows.append(f'<p class="cv-skill-row"><span class="cv-skill-label">{_esc(cat)}:</span> {_esc(vals)}</p>')
            elif isinstance(skills_val, list):
                flat_items: list[str] = []
                for entry in skills_val:
                    if isinstance(entry, dict):
                        cat = _pick_localized(entry.get("category") or entry.get("group") or "", lang)
                        items = entry.get("items") or entry.get("skills") or []
                        vals = ", ".join(str(x) for x in items) if isinstance(items, list) else str(items)
                        rows.append(f'<p class="cv-skill-row"><span class="cv-skill-label">{_esc(cat)}:</span> {_esc(vals)}</p>')
                    else:
                        flat_items.append(str(entry))
                if flat_items:
                    rows.append(f'<p class="cv-skill-row">{_esc(", ".join(flat_items))}</p>')
            if rows:
                sections_rendered.append(
                    f'<section class="cv-section"><h2 class="cv-section-title">{sec_title}</h2>'
                    f'{"".join(rows)}</section>'
                )

        elif sec_key in {"projects", "publications", "awards"} and cv[sec_key]:
            entries_html: list[str] = []
            for item in cv[sec_key]:
                if isinstance(item, str):
                    entries_html.append(f"<li>{_esc(item)}</li>")
                elif isinstance(item, dict):
                    name = _pick_localized(item.get("name") or item.get("title") or "", lang)
                    desc = _pick_localized(item.get("description") or item.get("summary") or "", lang)
                    dates = _format_dates(item) or str(item.get("year") or "")
                    head = f"<strong>{_esc(name)}</strong>" if name else ""
                    meta = f" ({_esc(dates)})" if dates else ""
                    body = f": {_esc(desc)}" if desc else ""
                    entries_html.append(f"<li>{head}{meta}{body}</li>")
            if entries_html:
                sections_rendered.append(
                    f'<section class="cv-section"><h2 class="cv-section-title">{sec_title}</h2>'
                    f'<ul class="cv-inline-list">{"".join(entries_html)}</ul></section>'
                )

        elif sec_key == "languages" and cv["languages"]:
            lang_items: list[str] = []
            for item in cv["languages"]:
                if isinstance(item, str):
                    lang_items.append(_esc(item))
                elif isinstance(item, dict):
                    lname = _pick_localized(item.get("language") or item.get("name") or "", lang)
                    prof = _pick_localized(item.get("proficiency") or item.get("level") or "", lang)
                    lang_items.append(f"{_esc(lname)} ({_esc(prof)})" if prof else _esc(lname))
            if lang_items:
                sections_rendered.append(
                    f'<section class="cv-section"><h2 class="cv-section-title">{sec_title}</h2>'
                    f'<p class="cv-summary">{" · ".join(lang_items)}</p></section>'
                )

    rendered = base_html
    replacements = {
        "{{LANG}}": _esc(cv["lang"]),
        "{{DIR}}": cv["dir"],
        "{{TITLE}}": _esc(f'{cv["full_name"]} — CV'),
        "{{PAPER_SIZE}}": paper_clean,
        "{{PAGE_MARGIN}}": margin,
        "{{MAX_WIDTH}}": max_width,
        "{{THEME_CSS}}": theme_css,
        "{{THEME_NAME}}": _esc(theme),
        "{{FULL_NAME}}": _esc(cv["full_name"]),
        "{{HEADLINE_HTML}}": headline_html,
        "{{CONTACT_HTML}}": contact_html,
        "{{PHOTO_HTML}}": photo_html,
        "{{SECTIONS_HTML}}": "\n".join(sections_rendered),
    }
    for token, value in replacements.items():
        rendered = rendered.replace(token, value)
    return rendered


# ---------------------------------------------------------------------------
# Pure Stdlib Minimal Valid .docx Generator (Roundtrips with career_ops ingest-doc)
# ---------------------------------------------------------------------------

def _docx_paragraph(text: str, *, bold: bool = False, size_half_pt: int | None = None, rtl: bool = False) -> str:
    ppr_parts: list[str] = []
    if rtl:
        ppr_parts.append("<w:bidi/>")
    ppr = f"<w:pPr>{''.join(ppr_parts)}</w:pPr>" if ppr_parts else ""

    rpr_parts: list[str] = []
    if bold:
        rpr_parts.append("<w:b/>")
    if size_half_pt is not None:
        rpr_parts.append(f'<w:sz w:val="{size_half_pt}"/>')
    if rtl:
        rpr_parts.append("<w:rtl/>")
    rpr = f"<w:rPr>{''.join(rpr_parts)}</w:rPr>" if rpr_parts else ""

    return f'<w:p>{ppr}<w:r>{rpr}<w:t xml:space="preserve">{xml_escape(text)}</w:t></w:r></w:p>'


def build_docx_file(cv: dict[str, Any], output_path: Path) -> None:
    rtl = cv["dir"] == "rtl"
    lang = cv["lang"]
    labels = cv["section_labels"]
    paras: list[str] = []

    if cv["full_name"]:
        paras.append(_docx_paragraph(cv["full_name"], bold=True, size_half_pt=34, rtl=rtl))
    if cv["headline"]:
        paras.append(_docx_paragraph(cv["headline"], size_half_pt=22, rtl=rtl))

    contact_parts = [p for p in (cv["location"], cv["phone"], cv["email"]) if p]
    contact_parts.extend(str(l.get("url") or "") for l in cv["links"] if l.get("url"))
    if contact_parts:
        paras.append(_docx_paragraph(" | ".join(contact_parts), size_half_pt=18, rtl=rtl))

    for sec in cv["section_order"]:
        sec_key = str(sec)
        sec_title = labels.get(sec_key, sec_key.replace("_", " ").title())

        if sec_key == "summary" and cv["summary"]:
            paras.append(_docx_paragraph(sec_title.upper(), bold=True, size_half_pt=22, rtl=rtl))
            paras.append(_docx_paragraph(cv["summary"], size_half_pt=20, rtl=rtl))

        elif sec_key == "licenses" and cv["licenses"]:
            paras.append(_docx_paragraph(sec_title.upper(), bold=True, size_half_pt=22, rtl=rtl))
            for item in cv["licenses"]:
                if isinstance(item, str):
                    paras.append(_docx_paragraph(f"• {item}", size_half_pt=20, rtl=rtl))
                elif isinstance(item, dict):
                    parts = [
                        str(_pick_localized(item.get("name") or item.get("title") or "", lang)),
                        str(_pick_localized(item.get("issuer") or item.get("authority") or "", lang)),
                        str(item.get("license_number") or item.get("id") or ""),
                    ]
                    paras.append(_docx_paragraph("• " + " — ".join(p for p in parts if p), size_half_pt=20, rtl=rtl))

        elif sec_key == "experience" and cv["experience"]:
            paras.append(_docx_paragraph(sec_title.upper(), bold=True, size_half_pt=22, rtl=rtl))
            for item in cv["experience"]:
                title = str(_pick_localized(item.get("title") or item.get("role") or "", lang))
                org = str(_pick_localized(item.get("company") or item.get("organization") or item.get("employer") or "", lang))
                dates = _format_dates(item)
                header = " | ".join(p for p in (title, org, dates) if p)
                paras.append(_docx_paragraph(header, bold=True, size_half_pt=20, rtl=rtl))
                bullets = _pick_localized(item.get("bullets") or item.get("highlights") or [], lang) or []
                if isinstance(bullets, list):
                    for b in bullets:
                        if b:
                            paras.append(_docx_paragraph(f"• {_pick_localized(b, lang)}", size_half_pt=19, rtl=rtl))

        elif sec_key == "education" and cv["education"]:
            paras.append(_docx_paragraph(sec_title.upper(), bold=True, size_half_pt=22, rtl=rtl))
            for item in cv["education"]:
                if isinstance(item, str):
                    paras.append(_docx_paragraph(item, size_half_pt=20, rtl=rtl))
                elif isinstance(item, dict):
                    parts = [
                        str(_pick_localized(item.get("degree") or item.get("program") or "", lang)),
                        str(_pick_localized(item.get("institution") or item.get("school") or "", lang)),
                        _format_dates(item) or str(item.get("year") or ""),
                    ]
                    paras.append(_docx_paragraph(" | ".join(p for p in parts if p), size_half_pt=20, rtl=rtl))

        elif sec_key == "skills" and cv["skills"]:
            paras.append(_docx_paragraph(sec_title.upper(), bold=True, size_half_pt=22, rtl=rtl))
            skills_val = cv["skills"]
            if isinstance(skills_val, dict):
                for cat, items in skills_val.items():
                    vals = ", ".join(str(x) for x in items) if isinstance(items, list) else str(items)
                    paras.append(_docx_paragraph(f"{cat}: {vals}", size_half_pt=20, rtl=rtl))
            elif isinstance(skills_val, list):
                flat = []
                for entry in skills_val:
                    if isinstance(entry, dict):
                        cat = _pick_localized(entry.get("category") or entry.get("group") or "", lang)
                        items = entry.get("items") or entry.get("skills") or []
                        vals = ", ".join(str(x) for x in items) if isinstance(items, list) else str(items)
                        paras.append(_docx_paragraph(f"{cat}: {vals}", size_half_pt=20, rtl=rtl))
                    else:
                        flat.append(str(entry))
                if flat:
                    paras.append(_docx_paragraph(", ".join(flat), size_half_pt=20, rtl=rtl))

        elif sec_key == "languages" and cv["languages"]:
            paras.append(_docx_paragraph(sec_title.upper(), bold=True, size_half_pt=22, rtl=rtl))
            parts = []
            for item in cv["languages"]:
                if isinstance(item, str):
                    parts.append(item)
                elif isinstance(item, dict):
                    lname = _pick_localized(item.get("language") or item.get("name") or "", lang)
                    prof = _pick_localized(item.get("proficiency") or item.get("level") or "", lang)
                    parts.append(f"{lname} ({prof})" if prof else str(lname))
            if parts:
                paras.append(_docx_paragraph(" · ".join(parts), size_half_pt=20, rtl=rtl))

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{''.join(paras)}<w:sectPr/></w:body>"
        "</w:document>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        "</Relationships>"
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".cv_", suffix=".docx.tmp", dir=str(output_path.parent))
    os.close(fd)
    try:
        with zipfile.ZipFile(tmp_name, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types)
            zf.writestr("_rels/.rels", rels_xml)
            zf.writestr("word/document.xml", document_xml)
        os.replace(tmp_name, output_path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


# ---------------------------------------------------------------------------
# Binary PDF QA & Manifest Update (100% Stdlib)
# ---------------------------------------------------------------------------

def inspect_pdf_binary(pdf_path: Path, target_pages: str) -> dict[str, Any]:
    raw = pdf_path.read_bytes()
    size_bytes = len(raw)
    sha256 = hashlib.sha256(raw).hexdigest()

    if not raw.startswith(b"%PDF"):
        return {
            "qa_passed": False,
            "error": "Output file does not start with %PDF header.",
            "pages": 0,
            "size_bytes": size_bytes,
            "sha256": sha256,
        }

    # Count /Type /Page (not /Pages)
    direct_pages = len(re.findall(rb"/Type\s*/Page\b(?!s)", raw))
    pages_counts = [int(m) for m in re.findall(rb"/Type\s*/Pages\b[^>]*/Count\s+(\d+)", raw)]
    page_count = direct_pages if direct_pages > 0 else (max(pages_counts) if pages_counts else 0)

    issues: list[str] = []
    if size_bytes >= 2_000_000:
        issues.append(f"PDF size {size_bytes} bytes exceeds 2,000,000 byte limit.")
    if page_count <= 0:
        issues.append("Could not detect any pages in PDF.")
    elif target_pages == "1" and page_count != 1:
        issues.append(f"Expected 1 page, got {page_count}.")
    elif target_pages == "2" and page_count > 2:
        issues.append(f"Expected <= 2 pages, got {page_count}.")

    return {
        "qa_passed": len(issues) == 0,
        "pages": page_count,
        "size_bytes": size_bytes,
        "sha256": sha256,
        "issues": issues,
    }


def update_manifest(data_dir: Path, entry: dict[str, Any]) -> Path:
    manifest_path = data_dir / "cvs" / "manifest.json"
    manifest = co.load_json_safe(manifest_path, {"builds": []})
    if not isinstance(manifest, dict):
        manifest = {"builds": []}
    builds = manifest.get("builds")
    if not isinstance(builds, list):
        builds = []
    builds = [b for b in builds if not (isinstance(b, dict) and b.get("path") == entry["path"])]
    builds.append(entry)
    manifest["builds"] = builds
    manifest["updated_at"] = entry["built_at"]
    co.atomic_write_json(manifest_path, manifest)
    return manifest_path


def render_pdf_chrome(html_path: Path, pdf_path: Path, browser: str, timeout: int = 45) -> None:
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cv_chrome_profile_") as tmp_profile:
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--force-device-scale-factor=1",
            "--font-render-hinting=none",
            "--no-first-run",
            "--no-default-browser-check",
            "--no-pdf-header-footer",
            f"--user-data-dir={tmp_profile}",
            f"--print-to-pdf={pdf_path}",
            html_path.resolve().as_uri(),
        ]
        if sys.platform != "win32":
            cmd.insert(3, "--no-sandbox")
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if proc.returncode != 0 or not pdf_path.exists():
            raise RuntimeError(
                f"Headless browser PDF render failed (rc={proc.returncode}): {proc.stderr.strip() or proc.stdout.strip()}"
            )


def render_with_rendercv(cv: dict[str, Any], output_path: Path) -> dict[str, Any]:
    rendercv_bin = shutil.which("rendercv")
    has_pkg = importlib.util.find_spec("rendercv") is not None
    if not rendercv_bin and not has_pkg:
        return {
            "ok": False,
            "error": (
                "Optional engine 'rendercv' is not installed. "
                "Install it with 'pip install rendercv' or use the zero-install default '--engine chrome'."
            ),
        }

    # Export minimal RenderCV YAML structure (using pure stdlib JSON/YAML-compatible syntax)
    yaml_payload = {
        "cv": {
            "name": cv["full_name"],
            "location": cv["location"],
            "email": cv["email"],
            "phone": cv["phone"],
            "sections": {
                "summary": [cv["summary"]] if cv["summary"] else [],
            },
        }
    }
    with tempfile.TemporaryDirectory(prefix="rendercv_build_") as tmp_dir:
        in_yaml = Path(tmp_dir) / "cv.yaml"
        in_yaml.write_text(json.dumps(yaml_payload, indent=2, ensure_ascii=False), encoding="utf-8")
        cmd = [rendercv_bin, "render", str(in_yaml), "--output-folder-name", str(output_path.parent)] if rendercv_bin else [
            sys.executable, "-m", "rendercv", "render", str(in_yaml), "--output-folder-name", str(output_path.parent)
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if proc.returncode != 0:
            return {"ok": False, "error": f"rendercv failed: {proc.stderr.strip() or proc.stdout.strip()}"}
    return {"ok": True, "engine": "rendercv", "output": str(output_path)}


def build_parser() -> argparse.ArgumentParser:
    default_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Zero-install 100% stdlib CV builder.")
    parser.add_argument("--root", default=str(default_root), help="Repository root directory.")
    parser.add_argument("--data-dir", default=None, help="Private data directory (defaults to <root>/private).")
    parser.add_argument("--profile", default=None, help="Override path to profile.json.")
    parser.add_argument("--tailor", default=None, help="Optional JSON file with role-specific tailoring overrides.")
    parser.add_argument("--track", default=None, help="CV track ID from profile.json.")
    parser.add_argument("--theme", default="modern-corporate", choices=list(THEMES), help="CSS print theme.")
    parser.add_argument("--lang", default="en", help="Language code (e.g., en, ar, fr, de, he).")
    parser.add_argument("--paper", default="A4", choices=["A4", "Letter"], help="Page size.")
    parser.add_argument("--target-pages", default="2", choices=["1", "2", "multi"], help="Target page count for QA.")
    parser.add_argument("--format", default="pdf", choices=["pdf", "docx", "html"], help="Output format.")
    parser.add_argument("--engine", default="chrome", choices=["chrome", "rendercv"], help="PDF render engine.")
    parser.add_argument("--html-only", action="store_true", help="Render standalone HTML only without invoking a browser.")
    parser.add_argument("--output", default=None, help="Optional output file path.")
    return parser


def main(argv: list[str] | None = None) -> int:
    co.configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    data_dir = Path(args.data_dir).resolve() if args.data_dir else (root / "private")
    profile_path = Path(args.profile).resolve() if args.profile else (data_dir / "profile.json")

    if not profile_path.exists():
        print(json.dumps({"ok": False, "error": f"Profile not found: {profile_path}"}, indent=2))
        return 1

    profile = co.load_json_safe(profile_path, {})
    tailor = co.load_json_safe(Path(args.tailor).resolve(), {}) if args.tailor else None
    cv = merge_cv_data(profile, args.track, tailor, args.lang)

    safe_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", f"{cv['track']}_{args.lang}_{args.theme}").strip("_") or "cv"
    out_format = "html" if args.html_only else args.format
    cvs_dir = data_dir / "cvs"
    cvs_dir.mkdir(parents=True, exist_ok=True)
    out_path = Path(args.output).resolve() if args.output else (cvs_dir / f"cv_{safe_slug}.{out_format}")
    now_utc = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    if out_format == "docx":
        build_docx_file(cv, out_path)
        raw_bytes = out_path.read_bytes()
        sha256 = hashlib.sha256(raw_bytes).hexdigest()
        entry = {
            "filename": out_path.name,
            "path": str(out_path),
            "track": cv["track"],
            "theme": args.theme,
            "lang": cv["lang"],
            "dir": cv["dir"],
            "paper": args.paper,
            "format": "docx",
            "size_bytes": len(raw_bytes),
            "sha256": sha256,
            "built_at": now_utc,
            "qa_passed": True,
        }
        manifest_path = update_manifest(data_dir, entry)
        print(json.dumps({"ok": True, "manifest": str(manifest_path), **entry}, indent=2, ensure_ascii=False))
        return 0

    rendered_html = render_cv_html(
        cv,
        root=root,
        data_dir=data_dir,
        theme=args.theme,
        paper=args.paper,
        target_pages=args.target_pages,
    )

    if out_format == "html":
        co.atomic_write_text(out_path, rendered_html)
        raw_bytes = out_path.read_bytes()
        sha256 = hashlib.sha256(raw_bytes).hexdigest()
        entry = {
            "filename": out_path.name,
            "path": str(out_path),
            "track": cv["track"],
            "theme": args.theme,
            "lang": cv["lang"],
            "dir": cv["dir"],
            "paper": args.paper,
            "format": "html",
            "size_bytes": len(raw_bytes),
            "sha256": sha256,
            "built_at": now_utc,
            "qa_passed": True,
        }
        manifest_path = update_manifest(data_dir, entry)
        print(json.dumps({"ok": True, "manifest": str(manifest_path), **entry}, indent=2, ensure_ascii=False))
        return 0

    # PDF output
    if args.engine == "rendercv":
        res = render_with_rendercv(cv, out_path)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if res.get("ok") else 1

    browser = find_browser()
    if not browser:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": (
                        "No Edge/Chrome/Chromium browser found for PDF rendering. "
                        "Set CHROME_PATH or pass --html-only / --format docx."
                    ),
                },
                indent=2,
            )
        )
        return 1

    with tempfile.TemporaryDirectory(prefix="cv_html_") as tmp_dir:
        html_file = Path(tmp_dir) / "cv.html"
        html_file.write_text(rendered_html, encoding="utf-8")
        try:
            render_pdf_chrome(html_file, out_path, browser)
        except Exception as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
            return 1

    qa = inspect_pdf_binary(out_path, args.target_pages)
    entry = {
        "filename": out_path.name,
        "path": str(out_path),
        "track": cv["track"],
        "theme": args.theme,
        "lang": cv["lang"],
        "dir": cv["dir"],
        "paper": args.paper,
        "format": "pdf",
        "browser": browser,
        "pages": qa["pages"],
        "size_bytes": qa["size_bytes"],
        "sha256": qa["sha256"],
        "qa_passed": qa["qa_passed"],
        "qa_issues": qa.get("issues", []),
        "built_at": now_utc,
    }
    manifest_path = update_manifest(data_dir, entry)
    print(json.dumps({"ok": qa["qa_passed"], "manifest": str(manifest_path), **entry}, indent=2, ensure_ascii=False))
    return 0 if qa["qa_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
