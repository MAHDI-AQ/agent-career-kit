"""Unit tests for dashboard/parser.py (100% Python stdlib)."""

from __future__ import annotations

import json
import os
import tempfile
import time
import unittest
from datetime import date
from pathlib import Path

from dashboard.parser import (
    CANONICAL_CSV_HEADERS,
    count_business_days,
    normalize_status,
    parse_dashboard_data,
    parse_weekend_spec,
)


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    lines = [",".join(CANONICAL_CSV_HEADERS)]
    for row in rows:
        vals = []
        for col in CANONICAL_CSV_HEADERS:
            v = row.get(col, "")
            if "," in v or '"' in v:
                v = '"' + v.replace('"', '""') + '"'
            vals.append(v)
        lines.append(",".join(vals))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class TestDashboardParser(unittest.TestCase):
    def test_stage_normalization(self) -> None:
        self.assertEqual(normalize_status("Submitted", 3, 14), "Submitted")
        self.assertEqual(normalize_status("Submitted", 14, 14), "No Reply Yet")
        self.assertEqual(normalize_status("Calls", 5, 14), "Calls")
        self.assertEqual(normalize_status("Phone screen", 5, 14), "Screening")
        self.assertEqual(normalize_status("Screening + Ghosted", 18, 14), "No Reply After Screen")
        self.assertEqual(normalize_status("No Reply After Screen", 20, 14), "No Reply After Screen")
        self.assertEqual(normalize_status("Technical Interview", 10, 14), "Interview")
        self.assertEqual(normalize_status("Offer received", 12, 14), "Offer")
        self.assertEqual(normalize_status("Rejected", 4, 14), "Rejected")
        self.assertEqual(normalize_status("Likely Ghosted", 16, 14), "No Reply Yet")
        self.assertEqual(normalize_status("Bounced", 1, 14), "Bounced")
        self.assertEqual(normalize_status("Skipped", 1, 14), "Skipped")

    def test_workweek_business_days_sat_sun_vs_fri_sat(self) -> None:
        # 2026-04-09 (Thu) -> 2026-04-13 (Mon):
        # Days after Thu: Fri(4), Sat(5), Sun(6), Mon(0)
        # Sat/Sun weekend ({5, 6}): Fri + Mon = 2 workdays
        # Fri/Sat weekend ({4, 5}): Sun + Mon = 2 workdays
        # Now test Thu 2026-04-09 -> Sun 2026-04-12:
        # Days after Thu: Fri(4), Sat(5), Sun(6)
        # Sat/Sun weekend ({5, 6}): Fri = 1 workday
        # Fri/Sat weekend ({4, 5}): Sun = 1 workday
        # Now test Wed 2026-04-08 -> Fri 2026-04-10:
        # Days after Wed: Thu(3), Fri(4)
        # Sat/Sun weekend ({5, 6}): Thu + Fri = 2 workdays
        # Fri/Sat weekend ({4, 5}): Thu only = 1 workday
        start = date(2026, 4, 8)
        end = date(2026, 4, 10)
        self.assertEqual(count_business_days(start, end, parse_weekend_spec("sat,sun")), 2)
        self.assertEqual(count_business_days(start, end, parse_weekend_spec("fri,sat")), 1)

    def test_dynamic_cities_and_empty_optional_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_csv(
                root / "tracker.csv",
                [
                    {
                        "Company": "Acme Cloud",
                        "Contact": "Alex Rivera",
                        "Email": "hiring@example.com",
                        "Channel": "Direct Email",
                        "City": "Austin, TX",
                        "Segment": "Cloud Infrastructure",
                        "CV ID": "cv-swe-v1",
                        "CV Track": "Backend",
                        "Date Sent": "2026-04-01",
                        "Role / Angle": "Senior Backend Engineer",
                        "Status": "Submitted",
                        "Notes": "Referred by former teammate; strong stack match",
                    },
                    {
                        "Company": "Nordic Bio",
                        "Contact": "Portal",
                        "Email": "https://careers.nordicbio.example/jobs/42",
                        "Channel": "Company Portal",
                        "City": "Remote (EU)",
                        "Segment": "Biotech",
                        "CV ID": "cv-data-v1",
                        "CV Track": "Data",
                        "Date Sent": "2026-03-10",
                        "Role / Angle": "Data Engineer",
                        "Status": "Submitted",
                    },
                    {
                        "Company": "Thames Health",
                        "Contact": "Recruiter",
                        "Email": "jobs@example.com",
                        "Channel": "LinkedIn",
                        "City": "London (Hybrid)",
                        "Segment": "Healthcare",
                        "CV ID": "cv-swe-v1",
                        "CV Track": "Backend",
                        "Date Sent": "2026-04-05",
                        "Role / Angle": "Platform Engineer",
                        "Status": "Screening + Ghosted",
                    },
                ],
            )

            data = parse_dashboard_data(root, today_override=date(2026, 4, 13))
            self.assertEqual(data["kpis"]["total_applications"], 3)
            self.assertEqual(data["kpis"]["no_reply_yet"], 1)  # Nordic Bio > 14 days silent
            self.assertEqual(data["kpis"]["no_reply_after_screen"], 1)  # Legacy Screening + Ghosted mapped
            self.assertEqual(data["kpis"]["followup_due"], 1)  # Acme Cloud: Direct Email, 8 workdays (Apr 1..Apr 13), <14d
            self.assertEqual(data["kpis"]["saved_answers_logged"], 0)
            self.assertEqual(data["registries"]["learned_answers_count"], 0)

            city_names = {c["name"] for c in data["by_city"]}
            self.assertEqual(city_names, {"Austin", "Remote", "Hybrid"})

    def test_optional_files_join_and_mtime_cache_invalidation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_csv(
                root / "tracker.csv",
                [
                    {
                        "Company": "Solstice AI",
                        "Contact": "Hiring Team",
                        "Email": "https://solstice.example/apply",
                        "Channel": "Company Portal",
                        "City": "Berlin",
                        "Segment": "AI Research",
                        "CV ID": "cv-ml-v2",
                        "CV Track": "ML Systems",
                        "Cover Letter ID": "cl-solstice-v1",
                        "Date Sent": "2026-04-10",
                        "Role / Angle": "ML Systems Engineer",
                        "Status": "Interview",
                    }
                ],
            )
            (root / "application-details.jsonl").write_text(
                json.dumps({
                    "company": "Solstice AI",
                    "date_sent": "2026-04-10",
                    "why_applied": "Strong inference systems team.",
                    "qa_pairs": [{"question": "Work authorization?", "answer": "Authorized"}],
                }) + "\n",
                encoding="utf-8",
            )
            (root / "cvs").mkdir()
            (root / "cvs" / "manifest.json").write_text(
                json.dumps({
                    "cvs": [{
                        "cv_id": "cv-ml-v2",
                        "status": "Active",
                        "is_active": True,
                        "track_audience": "ML Systems",
                        "external_filename": "Alex_Resume_ML.pdf",
                        "full_sha256": "abcdef1234567890abcdef1234567890",
                    }],
                    "cover_letters": [{
                        "cl_id": "cl-solstice-v1",
                        "status": "Sent",
                        "external_filename": "Alex_CoverLetter_Solstice.pdf",
                    }],
                }),
                encoding="utf-8",
            )
            (root / "learned-answers.json").write_text(
                json.dumps([{"question": "Notice period", "answer": "2 weeks"}]),
                encoding="utf-8",
            )
            (root / "human-review-queue.json").write_text(
                json.dumps([{"company": "Pending Co", "reason": "Verify salary range"}]),
                encoding="utf-8",
            )

            first = parse_dashboard_data(root, today_override=date(2026, 4, 13))
            self.assertEqual(first["kpis"]["saved_answers_logged"], 1)
            self.assertEqual(first["kpis"]["cover_letters_attached"], 1)
            self.assertEqual(first["kpis"]["human_review_pending"], 1)
            self.assertEqual(first["registries"]["learned_answers_count"], 1)
            app = first["applications"][0]
            self.assertIsNotNone(app["cv_meta"])
            self.assertEqual(app["cv_meta"]["external_filename"], "Alex_Resume_ML.pdf")
            self.assertIsNotNone(app["cl_meta"])
            self.assertTrue(app["cl_meta"]["registry_indexed"])
            self.assertEqual(app["answers_count"], 1)

            # Mutate tracker.csv with bumped mtime_ns and ensure cache invalidates
            time.sleep(0.02)
            _write_csv(
                root / "tracker.csv",
                [
                    {
                        "Company": "Solstice AI",
                        "City": "Berlin",
                        "Date Sent": "2026-04-10",
                        "Status": "Offer",
                    }
                ],
            )
            st = (root / "tracker.csv").stat()
            os.utime(root / "tracker.csv", ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000))

            second = parse_dashboard_data(root, today_override=date(2026, 4, 13))
            self.assertEqual(second["kpis"]["offer"], 1)
            self.assertEqual(second["applications"][0]["status"], "Offer")


if __name__ == "__main__":
    unittest.main()
