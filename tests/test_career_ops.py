#!/usr/bin/env python3
"""Pure stdlib unittest suite for career_ops.py, job_radar.py, and build_cv.py.

Exercises 3 completely different synthetic professions (Clinical Nurse with no
GitHub/photo, Bilingual Arabic/English CPA, and 2-Track Software Engineer)
to prove zero hardcoded tech or regional assumptions.
"""

from __future__ import annotations

import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_cv  # noqa: E402
import career_ops  # noqa: E402
import job_radar  # noqa: E402


def _run_cli(module: Any, argv: list[str]) -> tuple[int, dict[str, Any]]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = module.main(argv)
    raw = buf.getvalue().strip()
    return rc, json.loads(raw) if raw else {}


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def _make_nurse_workspace(root: Path) -> Path:
    """Clinical Nurse: NO GitHub, NO photo, US Letter / USD, clinical licenses."""
    data_dir = root / "nurse_clinical"
    data_dir.mkdir(parents=True, exist_ok=True)
    _write_json(
        data_dir / "profile.json",
        {
            "identity": {
                "full_name": "Elena Morales, RN, BSN",
                "headline": "Critical Care Registered Nurse (ICU / Telemetry)",
                "email": "elena.morales@example.com",
                "phone": "+1-555-0100",
                "location": "Austin, TX",
            },
            "tracks": {
                "primary": {
                    "headline": "Critical Care Registered Nurse (ICU / Telemetry)",
                }
            },
            "summary": "BSN-prepared critical care nurse with 6 years of high-acuity ICU and telemetry experience.",
            "licenses": [
                {"name": "Registered Nurse (RN)", "issuer": "Texas Board of Nursing", "license_number": "RN-994120", "expires": "2027-08"},
                {"name": "ACLS & BLS", "issuer": "American Heart Association", "expires": "2027-04"},
            ],
            "experience": [
                {
                    "id": "exp-icu",
                    "title": "ICU Registered Nurse",
                    "company": "St. Jude Regional Medical Center",
                    "location": "Austin, TX",
                    "start": "2021-03",
                    "end": "Present",
                    "bullets": [
                        "Managed 2-patient high-acuity ICU assignments including ventilator and CRRT support.",
                        "Reduced central-line bloodstream infections by 30% as unit safety champion.",
                    ],
                }
            ],
            "education": [
                {"degree": "Bachelor of Science in Nursing (BSN)", "institution": "University of Texas Health", "year": "2019"}
            ],
            "skills": {
                "Clinical": ["Ventilator Management", "CRRT", "Hemodynamic Monitoring", "Epic EHR"],
                "Leadership": ["Precepting", "Rapid Response Team", "Joint Commission Readiness"],
            },
        },
    )
    _write_json(
        data_dir / "preferences.json",
        {
            "timezone": "America/Chicago",
            "application_rules": {"max_roles_per_company": 2, "same_company_track_lock": True, "followup_days": 5},
            "pace_caps": {"daily_soft_cap": 5, "direct_daily_cap": 4, "linkedin_daily_cap": 3},
            "salary_policy": {
                "currency": "USD",
                "period": "annual",
                "zones": {
                    "texas_metro": {"cities": ["Austin", "Dallas", "Houston"], "min": 92000, "target": 102000, "max": 112000},
                    "default": {"min": 88000, "target": 95000, "max": 105000},
                },
            },
            "radar": {
                "positive_signals": ["ICU", "Critical Care", "Registered Nurse", {"pattern": "Telemetry", "weight": 1.5}],
                "hard_exclusions": ["Night Shift Only", {"pattern": "Unpaid", "reason": "unpaid_role"}],
                "locations": ["Austin", "Remote"],
            },
            "text_validation": {
                "forbidden_substrings": ["guaranteed cure"],
                "forbidden_regexes": [r"\bSSN:\s*\d{3}-\d{2}-\d{4}\b"],
            },
        },
    )
    return data_dir


def _make_bilingual_cpa_workspace(root: Path) -> Path:
    """Bilingual Arabic/English CPA: RTL Arabic + LTR English, A4 / EUR, dual-email rule, company aliases."""
    data_dir = root / "accountant_corporate"
    data_dir.mkdir(parents=True, exist_ok=True)
    _write_json(
        data_dir / "profile.json",
        {
            "identity": {
                "full_name": {"en": "Nadia Mansour, CPA", "ar": "نادية منصور، محاسب قانوني معتمد"},
                "headline": {"en": "Senior IFRS Financial Controller", "ar": "مراقب مالي أول — المعايير الدولية لإعداد التقارير المالية"},
                "email": "nadia.private@example.com",
                "public_brand_email": "hello@example.com",
                "phone": "+31-20-555-0199",
                "location": {"en": "Amsterdam, Netherlands", "ar": "أمستردام، هولندا"},
            },
            "tracks": {
                "primary": {"headline": {"en": "Senior IFRS Financial Controller", "ar": "مراقب مالي أول (IFRS)"}}
            },
            "summary": {
                "en": "Bilingual CPA specializing in IFRS statutory consolidation, multi-entity audits, and ERP controls.",
                "ar": "محاسب قانوني معتمد ثنائي اللغة متخصص في توحيد القوائم المالية وفق معايير IFRS والتدقيق المالي.",
            },
            "licenses": [
                {"name": {"en": "Certified Public Accountant (CPA)", "ar": "شهادة المحاسب القانوني المعتمد (CPA)"}, "issuer": "AICPA", "year": "2018"}
            ],
            "experience": [
                {
                    "id": "exp-ctrl",
                    "title": {"en": "Financial Controller", "ar": "مراقب مالي"},
                    "company": {"en": "Nordic Horizon Logistics BV", "ar": "نورديك هورايزون للخدمات اللوجستية"},
                    "start": "2020-01",
                    "end": "Present",
                    "bullets": {
                        "en": ["Led quarterly IFRS consolidation across 9 European subsidiaries."],
                        "ar": ["قيادة إعداد القوائم المالية الموحدة ربع السنوية لتسع شركات تابعة."],
                    },
                }
            ],
            "languages": [
                {"language": {"en": "Arabic", "ar": "العربية"}, "proficiency": {"en": "Native", "ar": "اللغة الأم"}},
                {"language": {"en": "English", "ar": "الإنجليزية"}, "proficiency": {"en": "Fluent", "ar": "طلاقة"}},
            ],
        },
    )
    _write_json(
        data_dir / "preferences.json",
        {
            "timezone": "Europe/Amsterdam",
            "company_aliases": {
                "nordic horizon": ["Nordic Horizon Logistics", "NH Logistics BV"],
            },
            "email_policy": {
                "public_brand_email": "hello@example.com",
                "reject_public_email_on_direct_apply": True,
                "reject_private_email_on_public": True,
            },
            "salary_policy": {
                "currency": "EUR",
                "period": "annual",
                "zones": {
                    "amsterdam": {"cities": ["Amsterdam", "Rotterdam"], "min": 85000, "target": 95000, "max": 105000},
                },
            },
        },
    )
    return data_dir


def _make_swe_workspace(root: Path) -> Path:
    """2-Track Software Engineer: dynamic tracks ['backend', 'ml_systems'], track-lock, pace caps."""
    data_dir = root / "software_engineer"
    data_dir.mkdir(parents=True, exist_ok=True)
    _write_json(
        data_dir / "profile.json",
        {
            "identity": {
                "full_name": "Devon Brooks",
                "headline": "Staff Distributed Systems Engineer",
                "email": "devon.brooks@example.com",
                "location": "Toronto, Canada",
                "github": "https://github.com/devon-example",
            },
            "tracks": {
                "backend": {"headline": "Staff Backend & Distributed Systems Engineer"},
                "ml_systems": {"headline": "Staff ML Inference & Systems Engineer"},
            },
            "summary": "Systems engineer building low-latency services and inference infrastructure.",
            "experience": [
                {
                    "id": "exp-dist",
                    "title": "Senior Backend Engineer",
                    "company": "Maple Cloud Systems",
                    "start": "2022-01",
                    "end": "Present",
                    "bullets": ["Cut p99 API latency by 45% via zero-copy serialization."],
                },
                {
                    "id": "exp-ml",
                    "title": "ML Infrastructure Engineer",
                    "company": "Boreal Labs",
                    "start": "2019-06",
                    "end": "2021-12",
                    "bullets": ["Scaled GPU batch serving pipeline to 120k requests/minute."],
                },
            ],
            "skills": ["Python", "Go", "Rust", "Kubernetes", "PostgreSQL"],
        },
    )
    _write_json(
        data_dir / "preferences.json",
        {
            "timezone": "America/Toronto",
            "application_rules": {"max_roles_per_company": 2, "same_company_track_lock": True, "followup_days": 7},
            "pace_caps": {"daily_soft_cap": 2, "direct_daily_cap": 1, "linkedin_daily_cap": 2},
            "salary_policy": {
                "currency": "CAD",
                "period": "annual",
                "zones": {
                    "toronto": {"cities": ["Toronto", "Waterloo"], "min": 170000, "target": 190000, "max": 210000},
                },
            },
        },
    )
    return data_dir


class TestCareerOpsMultiProfession(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tmp.name)
        self.nurse_dir = _make_nurse_workspace(self.tmp_path)
        self.cpa_dir = _make_bilingual_cpa_workspace(self.tmp_path)
        self.swe_dir = _make_swe_workspace(self.tmp_path)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_nurse_status_without_photo_or_github(self) -> None:
        rc, out = _run_cli(
            career_ops,
            ["--root", str(REPO_ROOT), "--data-dir", str(self.nurse_dir), "status", "--today", "2026-05-10"],
        )
        self.assertEqual(rc, 0)
        self.assertTrue(out["ok"])
        self.assertEqual(out["tracks"], ["primary"])
        self.assertTrue(out["documents"]["ok"])
        self.assertEqual(out["counts"]["active_rows"], 0)

    def test_swe_preflight_track_lock_duplicate_cap_and_log(self) -> None:
        # 1. Invalid dynamic track is blocked
        rc, out = _run_cli(
            career_ops,
            [
                "--root", str(REPO_ROOT), "--data-dir", str(self.swe_dir),
                "preflight", "--company", "Acme Corp", "--role", "Staff Backend Engineer",
                "--city", "Toronto", "--track", "nonexistent_track", "--today", "2026-05-10",
            ],
        )
        self.assertEqual(rc, 2)
        self.assertFalse(out["allowed"])
        self.assertEqual(out["reasons"][0]["code"], "invalid_track")

        # 2. Valid preflight returns CAD salary zone
        rc, out = _run_cli(
            career_ops,
            [
                "--root", str(REPO_ROOT), "--data-dir", str(self.swe_dir),
                "preflight", "--company", "Acme Corp", "--role", "Staff Backend Engineer",
                "--city", "Toronto", "--track", "backend", "--portal", "direct", "--today", "2026-05-10",
            ],
        )
        self.assertEqual(rc, 0)
        self.assertTrue(out["allowed"])
        self.assertEqual(out["expected_salary"]["currency"], "CAD")
        self.assertEqual(out["expected_salary"]["target"], 190000)

        # 3. Atomic log writes tracker.csv + application-details.jsonl + followup_date
        payload1 = self.tmp_path / "app1.json"
        _write_json(
            payload1,
            {
                "company": "Acme Corp",
                "role": "Staff Backend Engineer",
                "city": "Toronto",
                "track": "backend",
                "portal": "direct",
                "date": "2026-05-10",
                "url": "https://example.com/jobs/1",
                "notes": "Applied via careers portal",
            },
        )
        rc, logged = _run_cli(
            career_ops,
            ["--root", str(REPO_ROOT), "--data-dir", str(self.swe_dir), "log", "--json-file", str(payload1)],
        )
        self.assertEqual(rc, 0)
        self.assertTrue(logged["logged"])
        self.assertEqual(logged["row"]["followup_date"], "2026-05-17")
        self.assertTrue((self.swe_dir / "tracker.csv").exists())
        jsonl_lines = (self.swe_dir / "application-details.jsonl").read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(len(jsonl_lines), 1)
        self.assertEqual(json.loads(jsonl_lines[0])["company"], "Acme Corp")

        # 4. Duplicate role at same employer (with legal suffix variation) is blocked
        rc, dup = _run_cli(
            career_ops,
            [
                "--root", str(REPO_ROOT), "--data-dir", str(self.swe_dir),
                "preflight", "--company", "Acme Inc.", "--role", "Staff Backend Engineer (Core)",
                "--city", "Toronto", "--track", "backend", "--today", "2026-05-10",
            ],
        )
        self.assertEqual(rc, 2)
        self.assertFalse(dup["allowed"])
        codes = {r["code"] for r in dup["reasons"]}
        self.assertIn("duplicate_role", codes)

        # 5. Same-company CV track lock blocks switching to ml_systems
        rc, mismatch = _run_cli(
            career_ops,
            [
                "--root", str(REPO_ROOT), "--data-dir", str(self.swe_dir),
                "preflight", "--company", "Acme Corp", "--role", "GPU Compiler Engineer",
                "--city", "Toronto", "--track", "ml_systems", "--today", "2026-05-10",
            ],
        )
        self.assertEqual(rc, 2)
        self.assertIn("same_company_track_mismatch", {r["code"] for r in mismatch["reasons"]})

        # 6. Second distinct role on locked track succeeds (with soft pace advisory on direct)
        payload2 = self.tmp_path / "app2.json"
        _write_json(
            payload2,
            {
                "company": "Acme Corp",
                "role": "Distributed Storage Architect",
                "city": "Toronto",
                "track": "backend",
                "portal": "direct",
                "date": "2026-05-10",
            },
        )
        rc, logged2 = _run_cli(
            career_ops,
            ["--root", str(REPO_ROOT), "--data-dir", str(self.swe_dir), "log", "--json-file", str(payload2)],
        )
        self.assertEqual(rc, 0)
        self.assertTrue(logged2["logged"])

        # 7. Third role at same company hits max_roles_per_company=2
        rc, capped = _run_cli(
            career_ops,
            [
                "--root", str(REPO_ROOT), "--data-dir", str(self.swe_dir),
                "preflight", "--company", "Acme LLC", "--role", "Platform Reliability Lead",
                "--city", "Toronto", "--track", "backend", "--today", "2026-05-10",
            ],
        )
        self.assertEqual(rc, 2)
        self.assertIn("company_role_cap_reached", {r["code"] for r in capped["reasons"]})
        self.assertTrue(any(a["code"] == "daily_soft_cap_reached" for a in capped["advisories"]))

        # 8. Status reports Acme as maxed_employer
        rc, st = _run_cli(
            career_ops,
            ["--root", str(REPO_ROOT), "--data-dir", str(self.swe_dir), "status", "--today", "2026-05-10"],
        )
        self.assertEqual(rc, 0)
        self.assertEqual(len(st["maxed_employers"]), 1)
        self.assertEqual(st["maxed_employers"][0]["normalized_company"], "acme")

    def test_cpa_dual_email_validation_and_company_aliases(self) -> None:
        # Public brand email rejected on direct apply
        rc, bad_direct = _run_cli(
            career_ops,
            [
                "--root", str(REPO_ROOT), "--data-dir", str(self.cpa_dir),
                "validate-text", "--mode", "direct",
                "--text", "Please reach me at hello@example.com regarding the controller role.",
            ],
        )
        self.assertEqual(rc, 2)
        self.assertFalse(bad_direct["valid"])
        self.assertIn("public_email_on_direct_apply", {v["code"] for v in bad_direct["violations"]})

        # Private email rejected on public text
        rc, bad_public = _run_cli(
            career_ops,
            [
                "--root", str(REPO_ROOT), "--data-dir", str(self.cpa_dir),
                "validate-text", "--mode", "public",
                "--text", "Contact me at nadia.private@example.com or {{COMPANY_NAME}}.",
            ],
        )
        self.assertEqual(rc, 2)
        v_codes = {v["code"] for v in bad_public["violations"]}
        self.assertIn("private_email_on_public_text", v_codes)
        self.assertIn("unresolved_placeholder", v_codes)

        # Clean direct text passes
        rc, good = _run_cli(
            career_ops,
            [
                "--root", str(REPO_ROOT), "--data-dir", str(self.cpa_dir),
                "validate-text", "--mode", "direct",
                "--text", "Please reach me at nadia.private@example.com for the IFRS Controller role.",
            ],
        )
        self.assertEqual(rc, 0)
        self.assertTrue(good["valid"])

        # Company alias normalization merges NH Logistics BV -> nordic horizon
        rc, pre = _run_cli(
            career_ops,
            [
                "--root", str(REPO_ROOT), "--data-dir", str(self.cpa_dir),
                "preflight", "--company", "NH Logistics BV", "--role", "IFRS Controller", "--city", "Amsterdam",
            ],
        )
        self.assertEqual(rc, 0)
        self.assertEqual(pre["normalized_company"], "nordic horizon")
        self.assertEqual(pre["expected_salary"]["currency"], "EUR")

    def test_learn_qa_profile_and_queue_lifecycle(self) -> None:
        # Upsert answer
        rc, l1 = _run_cli(
            career_ops,
            [
                "--root", str(REPO_ROOT), "--data-dir", str(self.nurse_dir),
                "learn", "--key", "shift_preference",
                "--question", "What shifts are you available to work?",
                "--answer", "Day shift (3x12h) with rotating weekends.",
                "--keywords", "shift,schedule,hours,day shift",
            ],
        )
        self.assertEqual(rc, 0)
        self.assertEqual(l1["action"], "inserted")

        # Idempotent update
        rc, l2 = _run_cli(
            career_ops,
            [
                "--root", str(REPO_ROOT), "--data-dir", str(self.nurse_dir),
                "learn", "--key", "shift_preference",
                "--question", "What shifts are you available to work?",
                "--answer", "Day shift (7am-7pm, 3x12h).",
            ],
        )
        self.assertEqual(rc, 0)
        self.assertEqual(l2["action"], "updated")
        self.assertEqual(l2["total_answers"], 1)

        # Hybrid QA lookup
        rc, qa_out = _run_cli(
            career_ops,
            ["--root", str(REPO_ROOT), "--data-dir", str(self.nurse_dir), "qa", "--query", "preferred shift hours"],
        )
        self.assertEqual(rc, 0)
        self.assertGreaterEqual(len(qa_out["matches"]), 1)
        self.assertEqual(qa_out["matches"][0]["key"], "shift_preference")

        # Profile merge
        rc, prof = _run_cli(
            career_ops,
            ["--root", str(REPO_ROOT), "--data-dir", str(self.nurse_dir), "profile"],
        )
        self.assertEqual(rc, 0)
        self.assertEqual(len(prof["learned_answers"]), 1)

        # Queue add / dedupe / list / resolve
        rc, q1 = _run_cli(
            career_ops,
            [
                "--root", str(REPO_ROOT), "--data-dir", str(self.nurse_dir),
                "queue-add", "--company", "Mercy Hospital", "--role", "ICU RN", "--reason", "CAPTCHA gate",
            ],
        )
        self.assertEqual(rc, 0)
        self.assertEqual(q1["action"], "added")
        qid = q1["item"]["id"]

        rc, q_dup = _run_cli(
            career_ops,
            [
                "--root", str(REPO_ROOT), "--data-dir", str(self.nurse_dir),
                "queue-add", "--company", "mercy hospital!", "--role", "ICU RN", "--reason", "captcha gate",
            ],
        )
        self.assertEqual(rc, 0)
        self.assertEqual(q_dup["action"], "duplicate_existing")

        rc, q_list = _run_cli(
            career_ops,
            ["--root", str(REPO_ROOT), "--data-dir", str(self.nurse_dir), "queue-list", "--status", "pending"],
        )
        self.assertEqual(rc, 0)
        self.assertEqual(q_list["count"], 1)

        rc, q_res = _run_cli(
            career_ops,
            [
                "--root", str(REPO_ROOT), "--data-dir", str(self.nurse_dir),
                "queue-resolve", "--id", qid, "--resolution", "Completed by user",
            ],
        )
        self.assertEqual(rc, 0)
        self.assertEqual(q_res["item"]["status"], "resolved")

    def test_ingest_doc_txt_pdf_and_docx_table(self) -> None:
        txt_file = self.tmp_path / "resume.txt"
        txt_file.write_text("Elena Morales\nCritical Care RN\nAustin, TX\n", encoding="utf-8")
        rc, out_txt = _run_cli(career_ops, ["ingest-doc", "--file", str(txt_file)])
        self.assertEqual(rc, 0)
        self.assertIn("Critical Care RN", out_txt["text"])

        pdf_file = self.tmp_path / "resume.pdf"
        pdf_file.write_bytes(b"%PDF-1.4\n%%EOF\n")
        rc, out_pdf = _run_cli(career_ops, ["ingest-doc", "--file", str(pdf_file)])
        self.assertEqual(rc, 0)
        self.assertEqual(out_pdf["format"], "pdf")

        # Synthetic .docx with paragraph + table
        docx_file = self.tmp_path / "sample.docx"
        doc_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body>"
            "<w:p><w:r><w:t>Elena Morales, RN</w:t></w:r></w:p>"
            "<w:tbl><w:tr>"
            "<w:tc><w:p><w:r><w:t>License</w:t></w:r></w:p></w:tc>"
            "<w:tc><w:p><w:r><w:t>RN-994120</w:t></w:r></w:p></w:tc>"
            "</w:tr></w:tbl>"
            "</w:body></w:document>"
        )
        with zipfile.ZipFile(docx_file, "w") as zf:
            zf.writestr("word/document.xml", doc_xml)
        rc, out_docx = _run_cli(career_ops, ["ingest-doc", "--file", str(docx_file)])
        self.assertEqual(rc, 0)
        self.assertEqual(out_docx["format"], "docx")
        self.assertIn("Elena Morales, RN", out_docx["text"])
        self.assertEqual(len(out_docx["tables"]), 1)
        self.assertIn("RN-994120", out_docx["text"])


class TestJobRadarNineATS(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tmp.name)
        self.nurse_dir = _make_nurse_workspace(self.tmp_path)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_all_9_ats_connectors_and_filtering(self) -> None:
        # Seed tracker with one existing application so radar filters duplicate
        tracker_path = self.nurse_dir / "tracker.csv"
        with tracker_path.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=career_ops.DEFAULT_TRACKER_COLUMNS)
            w.writeheader()
            w.writerow(
                {
                    "id": "app-1",
                    "date": "2026-05-09",
                    "company": "GreenHealth",
                    "normalized_company": "greenhealth",
                    "role": "ICU Registered Nurse",
                    "city": "Austin",
                    "track": "primary",
                    "portal": "direct",
                    "status": "applied",
                }
            )

        portals_path = self.nurse_dir / "portals.json"
        _write_json(
            portals_path,
            {
                "portals": [
                    {"ats": "workday", "company": "WorkdayMed", "base_url": "https://wd.example.com", "tenant": "wmed", "site": "careers"},
                    {"ats": "oracle_hcm", "company": "OracleCare", "base_url": "https://ohcm.example.com", "site_number": "CX_1"},
                    {"ats": "smartrecruiters", "company": "SmartClinic", "slug": "smartclinic"},
                    {"ats": "workable", "company": "WorkableHealth", "slug": "workablehealth"},
                    {"ats": "recruitee", "company": "RecruiteeCare", "slug": "recruiteecare"},
                    {"ats": "personio", "company": "PersonioMed", "slug": "personiomed"},
                    {"ats": "greenhouse", "company": "GreenHealth", "slug": "greenhealth"},
                    {"ats": "lever", "company": "LeverCare", "slug": "levercare"},
                    {"ats": "ashby", "company": "AshbyClinic", "slug": "ashbyclinic"},
                ]
            },
        )

        def mock_fetch(url: str, method: str, headers: Any, body: Any, timeout: float) -> tuple[int, bytes]:
            if "wday/cxs" in url:
                return 200, json.dumps({
                    "jobPostings": [{"title": "Critical Care ICU Nurse", "locationsText": "Austin, TX", "externalPath": "/job/1", "bulletFields": ["WD-1"]}]
                }).encode("utf-8")
            if "recruitingCEJobRequisitions" in url:
                return 200, json.dumps({
                    "items": [{"requisitionList": [{"Id": "OH-1", "Title": "Telemetry Registered Nurse", "PrimaryLocation": "Austin, TX"}]}]
                }).encode("utf-8")
            if "smartrecruiters" in url:
                return 200, json.dumps({
                    "content": [{"id": "SR-1", "name": "ICU Charge Nurse", "location": {"city": "Austin", "country": "US"}}]
                }).encode("utf-8")
            if "workable" in url:
                return 200, json.dumps({
                    "results": [{"shortcode": "WK-1", "title": "Night Shift Only ICU Nurse", "location": {"city": "Austin"}}]
                }).encode("utf-8")
            if "recruitee" in url:
                return 200, json.dumps({
                    "offers": [{"id": 51, "title": "Registered Nurse - Telemetry", "location": "Austin, TX", "careers_url": "https://recruiteecare.recruitee.com/o/51"}]
                }).encode("utf-8")
            if "personio" in url:
                xml_body = (
                    "<workzag-jobs><position><id>P-1</id><name>Clinical ICU Nurse</name>"
                    "<office>Austin</office><department>Critical Care</department></position></workzag-jobs>"
                )
                return 200, xml_body.encode("utf-8")
            if "greenhouse" in url:
                return 200, json.dumps({
                    "jobs": [{"id": 77, "title": "ICU Registered Nurse", "location": {"name": "Austin, TX"}, "absolute_url": "https://boards.greenhouse.io/gh/77"}]
                }).encode("utf-8")
            if "lever" in url:
                return 200, json.dumps([
                    {"id": "LV-1", "text": "Critical Care Educator RN", "categories": {"location": "Austin, TX"}, "hostedUrl": "https://jobs.lever.co/lc/1"}
                ]).encode("utf-8")
            if "ashbyhq" in url:
                return 200, json.dumps({
                    "jobs": [{"id": "AS-1", "title": "ICU Telemetry Specialist", "location": "Remote", "jobUrl": "https://jobs.ashbyhq.com/ac/1", "isRemote": True}]
                }).encode("utf-8")
            raise AssertionError(f"Unexpected URL: {url}")

        res = job_radar.run_radar(
            root=REPO_ROOT,
            data_dir=self.nurse_dir,
            portals_path=portals_path,
            use_jobspy=True,
            fetcher=mock_fetch,
        )
        self.assertTrue(res["ok"])
        self.assertEqual(len(res["supported_ats"]), 9)
        self.assertEqual(res["counts"]["total_fetched"], 9)
        # 1 filtered by duplicate_tracked_role (GreenHealth ICU Registered Nurse)
        # 1 filtered by hard_exclusion:Night Shift Only (WorkableHealth)
        self.assertEqual(res["counts"]["filtered_out"], 2)
        self.assertEqual(res["counts"]["accepted"], 7)
        reasons = {f["filter_reason"] for f in res["filtered_out"]}
        self.assertIn("duplicate_tracked_role", reasons)
        self.assertIn("hard_exclusion:Night Shift Only", reasons)
        # Top scored jobs have positive score from Nurse preferences (zero hardcoded tech assumptions!)
        self.assertGreater(res["jobs"][0]["score"], 0)
        # Graceful jobspy report
        self.assertIn("jobspy", res)


class TestBuildCVAndRoundtrip(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tmp.name)
        self.nurse_dir = _make_nurse_workspace(self.tmp_path)
        self.cpa_dir = _make_bilingual_cpa_workspace(self.tmp_path)
        self.swe_dir = _make_swe_workspace(self.tmp_path)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_all_5_themes_and_rtl_and_tailor_html(self) -> None:
        for theme in build_cv.THEMES:
            rc, out = _run_cli(
                build_cv,
                [
                    "--root", str(REPO_ROOT), "--data-dir", str(self.nurse_dir),
                    "--theme", theme, "--paper", "Letter", "--html-only",
                ],
            )
            self.assertEqual(rc, 0, msg=f"Theme {theme} failed: {out}")
            html_text = Path(out["path"]).read_text(encoding="utf-8")
            self.assertIn("Elena Morales, RN, BSN", html_text)
            self.assertIn("size: Letter;", html_text)
            self.assertNotIn("cv-photo", html_text.split("</style>")[-1])

        # Bilingual Arabic RTL check
        rc, ar_out = _run_cli(
            build_cv,
            [
                "--root", str(REPO_ROOT), "--data-dir", str(self.cpa_dir),
                "--theme", "classic-executive", "--lang", "ar", "--paper", "A4", "--html-only",
            ],
        )
        self.assertEqual(rc, 0)
        self.assertEqual(ar_out["dir"], "rtl")
        ar_html = Path(ar_out["path"]).read_text(encoding="utf-8")
        self.assertIn('lang="ar" dir="rtl"', ar_html)
        self.assertIn("نادية منصور", ar_html)
        self.assertIn("الخبرات العملية", ar_html)

        # 2-track SWE with tailor JSON
        tailor_path = self.tmp_path / "tailor.json"
        _write_json(
            tailor_path,
            {
                "headline": "Principal Inference Systems Engineer",
                "selected_experience_ids": ["exp-ml"],
            },
        )
        rc, swe_out = _run_cli(
            build_cv,
            [
                "--root", str(REPO_ROOT), "--data-dir", str(self.swe_dir),
                "--track", "ml_systems", "--tailor", str(tailor_path),
                "--theme", "technical-compact", "--html-only",
            ],
        )
        self.assertEqual(rc, 0)
        swe_html = Path(swe_out["path"]).read_text(encoding="utf-8")
        self.assertIn("Principal Inference Systems Engineer", swe_html)
        self.assertIn("Boreal Labs", swe_html)
        self.assertNotIn("Maple Cloud Systems", swe_html)

    def test_docx_build_and_ingest_doc_roundtrip(self) -> None:
        rc, built = _run_cli(
            build_cv,
            [
                "--root", str(REPO_ROOT), "--data-dir", str(self.nurse_dir),
                "--format", "docx", "--theme", "modern-corporate",
            ],
        )
        self.assertEqual(rc, 0)
        docx_path = Path(built["path"])
        self.assertTrue(docx_path.exists())

        # Roundtrip through career_ops.py ingest-doc
        rc_in, ingested = _run_cli(career_ops, ["ingest-doc", "--file", str(docx_path)])
        self.assertEqual(rc_in, 0)
        self.assertEqual(ingested["format"], "docx")
        self.assertIn("Elena Morales, RN, BSN", ingested["text"])
        self.assertIn("RN-994120", ingested["text"])
        self.assertIn("St. Jude Regional Medical Center", ingested["text"])

    def test_pdf_render_if_browser_available(self) -> None:
        browser = build_cv.find_browser()
        if not browser:
            self.skipTest("No Edge/Chrome/Chromium binary found on host.")

        rc, built = _run_cli(
            build_cv,
            [
                "--root", str(REPO_ROOT), "--data-dir", str(self.nurse_dir),
                "--theme", "modern-corporate", "--paper", "Letter", "--target-pages", "1",
            ],
        )
        self.assertEqual(rc, 0, msg=f"PDF build failed: {built}")
        self.assertTrue(built["qa_passed"])
        self.assertEqual(built["pages"], 1)
        self.assertLess(built["size_bytes"], 2_000_000)
        self.assertTrue(Path(built["path"]).exists())
        manifest = json.loads((self.nurse_dir / "cvs" / "manifest.json").read_text(encoding="utf-8"))
        self.assertTrue(any(b["sha256"] == built["sha256"] for b in manifest["builds"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
