---
name: job-scout
description: Discovers and scores job opportunities across broad regional boards, 9 direct employer ATS platforms, and ad-hoc user leads using a disciplined 1-5 sniper fit rubric.
---

# Job Scout

Find high-signal, realistic job leads across all industries and regions, filter out noise and bad fits, and present clear decisions using the `1–5` Sniper Fit Rubric.

## Core Rules

1. **Invisible Plumbing:** Present opportunities to the user like a sharp career scout — company, role, location/schedule, why it fits, and any honest gaps. Never dump raw scraper logs, JSON schemas, or CLI flags.
2. **Quality Over Volume:** Never pad a shortlist with stale reposts, obvious mismatches, or roles that violate the user's hard exclusions or honest boundaries.
3. **Always Deduplicate:** Check every candidate lead against `private/tracker.csv` before scoring so you never surface a job already applied to or rejected.

---

## 3-Channel Universal Discovery Funnel

Load `private/profile.json`, `private/preferences.json`, `private/portals.json`, and the active `locales/*.json` pack before scouting.

### Channel 1 — Broad Aggregators & Regional Boards
- Read the user's target region(s) and recommended boards from `locales/*.json` (e.g., Indeed, LinkedIn, Glassdoor, Reed/Totaljobs, StepStone, Bayt/GulfTalent/Wuzzuf, Seek, Naukri, NHS Jobs, HealthcareJobSite, etc.).
- Run `scripts/job_radar.py` (using optional `python-jobspy` when installed) for broad structured discovery:
  ```bash
  python scripts/job_radar.py --preferences private/preferences.json --mode boards
  ```
- Supplement with native web search and browser inspection for niche, clinical, academic, government, or local boards not covered by aggregators.

### Channel 2 — 9-ATS Direct Employer Monitor
- Query the user's dream employers directly from `private/portals.json` to catch fresh openings before aggregators index them:
  ```bash
  python scripts/job_radar.py --portals private/portals.json
  ```
- Supported direct ATS platforms (9):
  1. **Workday**
  2. **Oracle HCM**
  3. **SmartRecruiters**
  4. **Workable**
  5. **Recruitee**
  6. **Personio**
  7. **Greenhouse**
  8. **Lever**
  9. **Ashby**
- If a dream employer uses a custom careers page outside these 9, check it cleanly via web search or browser fetch.

### Channel 3 — "Drop Any Lead" Intake
Accept any ad-hoc lead the user shares in any format:
- WhatsApp / social media job flyer images (read visually and extract text/contact details)
- Raw job URLs
- Forwarded recruiter emails or LinkedIn messages
- Referral notes or PDF job descriptions

Normalize every dropped lead into the same structured summary (company, role, location/shift, application URL or email, key requirements, deadline) and score it with the exact same rubric below.

---

## Pre-Filter (Instant Disqualifiers)

Drop or flag immediately before deep scoring if a lead hits any hard exclusion in `private/preferences.json`:
- Excluded employer (e.g., current employer or user-blacklisted company)
- Incompatible work authorization / explicit "no sponsorship" when sponsorship is required
- Missing mandatory active license/credential that the user does not hold (e.g., required state RN license, CPA, Bar admission, PE)
- Hard violation of shift/schedule boundaries, location/remote constraint, or compensation floor
- Expired or closed posting

---

## Sniper 1–5 Fit Rubric

Score every surviving lead on **5 dimensions** (`1.0` to `5.0` each) and compute the weighted/overall fit score:

1. **Role / Skill Fit (1–5):** How closely the day-to-day responsibilities match the user's verified `private/profile.json` proof points. Penalize heavily if a core requirement collides with the user's **"Answer No / 0 Years"** boundary list.
2. **Seniority Realism (1–5):** Does the required experience level match the user's dual years matrix without extreme over-stretching or severe under-leveling?
3. **Freshness (1–5):** Recently posted (`<= 7 days` ideal), active on the employer's primary ATS, not a ghost/recycled listing.
4. **Environment / Schedule Fit (1–5):** Matches remote/hybrid/onsite preference, shift/on-call boundaries, work setting (hospital, agency, corporate, startup, etc.), and geo-tiered salary zone.
5. **Employer / Location Leverage (1–5):** Dream-employer bonus, strong reputation/growth trajectory, or high-value location/visa alignment.

### Decision Thresholds

| Score | Decision | Action |
|---|---|---|
| **`>= 4.0`** | **Ready** | Present concisely and queue/proceed to `ats-applier` (respecting user's `confirm_before_submit` vs. `autopilot` setting). |
| **`3.0 – 3.9`** | **Ask User** | Present a crisp 3-line brief with **honest pros** and **specific gaps** (e.g., "Great hospital and day shift, but asks for 2 years of charge-nurse experience which is on your boundary list"). Let the user say yes or skip. |
| **`< 3.0`** | **Skip** | Do not waste the user's attention. Record silently if needed, or explain briefly only if the user explicitly dropped that lead. |

---

## Presentation Format (User-Facing)

Keep scout reports scannable and plain-English:
- Group by **Ready to Apply (`>= 4.0`)** and **Worth Your Call (`3.0–3.9`)**.
- For each lead show: **Company — Role** | Location / Shift / Pay (if listed) | Score | 1-line why it fits | 1-line honest gap (if any) | Direct link.
- Offer to start applying to the Ready list (or tailor a CV for a standout role).
