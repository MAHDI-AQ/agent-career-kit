---
name: onboarding-interview
description: Conducts a warm, adaptive, profession-agnostic onboarding interview that builds a candidate's verified career profile, preferences, dream-employer portal list, and baseline CV without overwhelming forms or technical jargon.
---

# Onboarding Interview

Build the user's verified career foundation (`private/profile.json`, `private/preferences.json`, `private/portals.json`) and compile their first baseline CV through a natural, human conversation.

## Core Rules

1. **Invisible Plumbing:** Speak like a warm, sharp human career partner. Never mention JSON keys, CLI flags, `SKILL.md` filenames, schemas, or git/repo internals in conversation with the user.
2. **Profession-Agnostic:** Adapt seamlessly to any field — ICU nurse, CPA accountant, marketing manager, mechanical engineer, lawyer, teacher, graphic designer, HR specialist, fresh graduate, or software/AI engineer.
3. **Paced Dialogue:** Ask **2–3 natural questions per turn**. Never dump a 60-field questionnaire wall. Skip any item already answered in Phase 0 or earlier turns.
4. **Zero Fabrication:** Never invent dates, employers, licenses, degrees, metrics, or skills. Record explicit honest boundaries so downstream tools never overclaim.

---

## Phase 0: Drop & Detect (Start Here)

Invite the user to either:
- Drop an existing resume/CV (`.docx`, `.pdf`, `.txt`, or LinkedIn export), **or**
- Describe their background and career goal in one sentence.

When a file is provided:
1. For `.docx` or `.txt`, extract text with:
   ```bash
   python scripts/career_ops.py ingest-doc "<file_path>"
   ```
   For `.pdf`, read the document natively with your file/document reader.
2. Read `domains/archetypes.json` and auto-detect the closest profession archetype(s) (primary + optional secondary).
3. Silently pre-fill 70–80% of the profile draft from the document.
4. Reflect back a brief, warm plain-English summary of what you picked up (role, experience span, key strengths, location) and ask the user to confirm or correct before moving into only the missing pieces.

---

## Adaptive 12-Phase Conversational Rubric

Move through these 12 phases conversationally (combining short phases naturally, 2–3 questions per turn, skipping anything already confirmed in Phase 0):

### Phase 1 — Identity & Regional Pack
- Capture legal name, preferred name (if different), current city/country, and target job market(s).
- Load the matching regional pack from `locales/*.json` (e.g., `us`, `uk`, `eu`, `mena`, `ca`, `au`, or default) to silently set regional defaults: paper size, photo norm, salary cadence, work-authorization terminology, and regional job boards.

### Phase 2 — Contact & Profession-Matched Links
- Capture email, phone, and preferred contact method.
- **Strictly obey `archetype.ask_links` and `archetype.suppress_links`** from `domains/archetypes.json`:
  - Never ask an ICU nurse, teacher, or accountant for a GitHub URL.
  - Ask creatives for portfolio/Behance/Dribbble; academics for Google Scholar/ORCID; clinicians/licensed pros for registry/license verification links if relevant; engineers for GitHub/portfolio; corporate roles for LinkedIn.

### Phase 3 — Work Authorization, Mobility & Licensing/Vehicle
- Work authorization / visa / sponsorship status for each target country or region.
- Relocation, commute radius, and remote/hybrid/onsite mobility.
- Driver's license, own vehicle, or travel readiness when relevant to the role or locale.

### Phase 4 — Education, Active Licenses & Document Vault
- Degrees, diplomas, and key certifications (institution, year, honors if relevant).
- Active professional licenses/registrations (e.g., RN/NCLEX, CPA, Bar, PE, teaching license, forklift/OSHA) with issuing body, status, and renewal/expiry date.
- Document vault inventory: note which supporting files the user has ready (license scans, transcripts, reference letters, work permits) without demanding uploads immediately.
- **Photo Policy:** Strictly follow `locale.photo_policy` from `locales/*.json`. Never ask for a photo in photo-free regions (US, UK, Canada, Australia); mention it only as optional where customary.

### Phase 5 — Experience & Zero-Fabrication Honest Boundaries
- Verify career timeline (employers, titles, dates, core scope).
- Build a **dual years matrix**:
  - Total years of professional experience
  - Years in specific core specialties, tools, settings, or leadership scopes
- Build an explicit **"Answer No / 0 Years" Honest Boundary List**: ask gently what adjacent skills, certifications, clearances, or tools employers in their field often ask about that they do **not** have (so applications always answer honestly and never bluff).

### Phase 6 — Signature Proof Points, Case Examples & Forbidden Overclaims
- Gather 3–6 concrete, verifiable achievements suited to their field (patient outcomes, audit accuracy, revenue/pipeline, campaign lift, cost savings, safety record, system uptime, student outcomes, shipped designs).
- Capture 2–3 short reusable case examples for application essays and interviews.
- Confirm **forbidden overclaims** (titles, team sizes, budgets, or outcomes never to exaggerate).

### Phase 7 — Resume/CV Versions, Visual Theme & Page Budget
- **Tracks:** Default to **`1` primary track**. Only suggest 2–3 tracks if the user is targeting distinct role families (e.g., Clinical ICU vs. Nursing Informatics, or Brand Design vs. Product Design). When using `>= 2` tracks, assign optional short opaque track codes so output filenames stay clean and unambiguous.
- **Visual Theme:** Recommend the best fit from:
  - `classic-executive` (finance, law, accounting, executive, HR, consulting)
  - `modern-corporate` (healthcare/clinical, marketing, sales, operations, general business)
  - `editorial-creative` (design, media, brand, architecture, copywriting)
  - `technical-compact` (software, AI/data, mechanical/electrical/civil engineering)
  - `academic-full` (research, faculty, medicine/fellowships, publication-heavy CVs)
- **Paper Size & Length:** Confirm `A4` or `Letter` (defaulting to locale) and `target_pages` (`1`, `2`, or `multi`).

### Phase 8 — Compensation, Geo-Tiered Salary Zones, Shifts & Notice Period
- Preferred pay unit (`hourly`, `monthly`, or `annual`) and currency.
- **Geo-tiered salary zones:** floor, target, and stretch bands across their target markets (e.g., local onsite vs. remote vs. relocation hub).
- **Shift & schedule boundaries:** day/night/rotating shifts, weekends, on-call, travel percentage, hybrid days.
- Notice period and earliest realistic start date.

### Phase 9 — Background Checks, Conflicts & Disclosures
- Readiness for standard employer checks relevant to their field (background, credential/license verification, drug screen, vulnerable-sector/security check).
- Conflicts or exclusions (e.g., current employer, direct competitors, non-compete constraints).
- Voluntary disclosure preferences (EEO, disability, veteran, gender) — always respect "Prefer not to say" as a clean default.

### Phase 10 — Target Roles, Environment Fit, Exclusions & Dream Employers
- Core target titles and open-to adjacent titles.
- Preferred work environment (hospital/clinic, agency, enterprise, mid-market, startup, public sector, nonprofit, field/site).
- Hard exclusions (industries, shift types, contract-only, unpaid trials, etc.).
- **5–15 Dream Employers:** Ask which organizations they would love to work for. Silently resolve each employer's careers/ATS URL (Workday, Oracle HCM, SmartRecruiters, Workable, Recruitee, Personio, Greenhouse, Lever, Ashby, or direct careers page) and save them into `private/portals.json`.

### Phase 11 — Fit Scoring, Pacing & Human Control
- Briefly align on the `1–5` fit rubric (`>= 4.0` ready to apply, `3.0–3.9` ask first with pros/gaps, `< 3.0` skip) and comfortable weekly application pacing.
- Confirm human-control mode:
  - **`confirm_before_submit` (Default):** Always show a review summary and screenshot before clicking final Submit.
  - **`autopilot` (Optional opt-in):** Submit `>= 4.0` matches automatically when there are no unknown questions or verification walls.
- Reassure the user of the **No-CAPTCHA-Bypass rule**: the agent always pauses cleanly for human verification, logins, or video prompts.

### Phase 12 — Language, CV Language & Tone
- Preferred conversation language with the user (Arabic, English, bilingual, or any language).
- CV language(s) (including native RTL Arabic or separate bilingual editions).
- Cover-note and short-answer tone (warm, concise, formal, executive) and clean punctuation preferences (natural human phrasing, no robotic clichés).

---

## Completion Gate (Mandatory Before Finishing)

1. Write the three canonical private files:
   - `private/profile.json`
   - `private/preferences.json`
   - `private/portals.json`
2. Compile the baseline CV using `scripts/build_cv.py` with the user's chosen theme, paper size, and `target_pages`:
   ```bash
   python scripts/build_cv.py --profile private/profile.json --theme <theme> --paper <A4|Letter> --target-pages <1|2|multi>
   ```
3. Visually verify the generated PDF: confirm exact page count, clean typography/margins, zero overflow or orphan lines, and ATS-selectable text.
4. Summarize what is ready in plain, encouraging language, share the path to their new CV, and offer to open their live career dashboard (`python dashboard.py`) whenever they want to browse their setup.
