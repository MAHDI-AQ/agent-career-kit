---
name: cv-builder
description: Builds verified, profession-tailored PDF and DOCX resumes/CVs from canonical profile data with visual theme selection, page-budget enforcement, native RTL Arabic support, and binary/visual QA.
---

# CV Builder

Generate clean, ATS-readable, visually sharp resumes and CVs tailored to any profession, region, and language without ever fabricating facts.

## Core Rules

1. **Invisible Plumbing:** When talking to the user, discuss their resume, layout, and highlights in plain language. Do not expose JSON keys, CLI flags, or template internals.
2. **Two-Layer Trust Boundary (Non-Negotiable):**
   - **Tier 1 — Canonical Truth (`private/profile.json`, `private/preferences.json`):** The single source of truth for employers, dates, titles, degrees, active licenses, metrics, and honest boundaries.
   - **Tier 2 — Derived CVs (`private/cvs/`):** Track-specific or job-tailored outputs generated from Tier 1. Tailoring may **reorder, emphasize, tighten, or omit** details to match a role, but must **NEVER** invent experience, inflate dates/titles, add unverified metrics, or contradict the user's "Answer No / 0 Years" boundary list.
   - If a user shares a genuinely new achievement during tailoring, update Tier 1 (`private/profile.json`) first, then rebuild Tier 2.

---

## Profession-to-Theme Selection Guide

Choose the visual theme that fits the user's industry expectations:

| Theme | Best Fit Professions | Visual Character |
|---|---|---|
| `classic-executive` | CPA/accounting, finance, law, corporate leadership, consulting, HR/operations | Conservative serif/clean hierarchy, traditional authority |
| `modern-corporate` | Healthcare/nursing/clinical, marketing, sales, project/product management, general business | Crisp sans-serif, scannable sections, balanced whitespace |
| `editorial-creative` | Graphic design, UX/UI, brand, copywriting, architecture, media, PR | Refined editorial spacing, subtle accent rhythm, portfolio-forward |
| `technical-compact` | Software/AI/data engineering, DevOps, mechanical/electrical/civil engineering, STEM | High-signal compact grid, skills/projects clarity |
| `academic-full` | Researchers, faculty, physicians/fellows, educators, grant/publication CVs | Structured multi-section academic layout (publications, teaching, grants) |

---

## Page Budget (`target_pages`) & Paper Size Rules

- **Paper Size:** Match the target employer's region from `locales/*.json` (`Letter` for US/Canada/Mexico; `A4` for UK, Europe, MENA, APAC, Latin America).
- **Photo Policy:** Respect `locale.photo_policy` — never include a headshot for US, UK, Canada, or Australia applications.
- **`target_pages` Guidelines:**
  - `1` — Early-career professionals, fresh graduates, and standard US/Canada corporate roles.
  - `2` — Senior/lead professionals, healthcare/clinical roles (with licenses, certifications, and unit rotations), UK/EU/MENA standard CVs, and 7+ years of experience.
  - `multi` — Academic, medical, research, or public-sector CVs with publications, presentations, teaching, and grants.
- **Zero Spillover Rule:** A `target_pages=1` CV must never spill 3 lines onto page 2; a `target_pages=2` CV must never spill onto page 3. Trim lower-signal bullets or tighten spacing before finalizing.

---

## Native RTL Arabic & Bilingual CV Authoring

When building an Arabic (`ar`) or bilingual CV:
1. **True RTL Layout:** Ensure the document sets `dir="rtl"` and `lang="ar"` cleanly, with right-aligned headings, mirrored bullet indentation, and an Arabic-native font (e.g., Cairo, IBM Plex Sans Arabic, or Noto Sans Arabic) at comfortable line-height (`1.45–1.6`).
2. **Bidirectional Safety:** Wrap phone numbers, email addresses, URLs, date ranges, and Latin acronyms (e.g., `CPA`, `ICU`, `IFRS`, `AWS`) in `<bdi>` or `dir="ltr"` spans so punctuation and digits never reverse.
3. **Natural Arabic Idiom:** Write in crisp, modern professional Arabic appropriate to the user's region and field — avoid literal word-for-word machine translation of English idioms.
4. **Separate vs. Combined Bilingual:** Default to two clean single-language files (one English, one Arabic) rather than squeezing both languages onto one crowded page, unless the employer explicitly asks for a combined bilingual file.

---

## Step-by-Step Build & Verification Workflow

### 1. Text Cleanliness Check
Before building, validate tailored summary/bullet text for banned overclaims, clean punctuation, and zero stray placeholders:
```bash
python scripts/career_ops.py validate-text --file "<draft_or_profile_path>"
```

### 2. Compile Primary PDF (Default Edge/Chrome Engine)
```bash
python scripts/build_cv.py \
  --profile private/profile.json \
  --theme <classic-executive|modern-corporate|editorial-creative|technical-compact|academic-full> \
  --paper <A4|Letter> \
  --target-pages <1|2|multi> \
  --out "private/cvs/<clean-output-name>.pdf"
```
- When building for a specific track (when the user has `>= 2` tracks), pass `--track <track_code>`.
- When building a job-tailored variant, pass the tailored overlay/config so Tier 1 stays untouched.

### 3. Optional Formats & Engines
- **Editable Word (`.docx`) for staffing agencies / recruiters:**
  ```bash
  python scripts/build_cv.py --profile private/profile.json --format docx --out "private/cvs/<clean-output-name>.docx"
  ```
- **Optional RenderCV / Typst Engine (when installed and requested):**
  ```bash
  python scripts/build_cv.py --profile private/profile.json --engine rendercv --out "private/cvs/<clean-output-name>.pdf"
  ```

### 4. Mandatory Binary & Visual QA
Never hand a CV to the user or upload it to an ATS until every check passes:
1. **Binary check:** Exit code `0`, non-zero file size, and valid PDF/DOCX structure.
2. **Exact page count:** Confirm rendered pages match `target_pages` (no trailing overflow page).
3. **ATS text check:** Confirm text is selectable and properly ordered (not rasterized into an image).
4. **Visual inspection:** Open or render page previews and inspect for clipped text, overlapping headers, broken RTL bidi punctuation, orphan section headings, or unbalanced whitespace.
5. **Fact parity:** Spot-check dates, licenses, contact details, and numbers against `private/profile.json`.
