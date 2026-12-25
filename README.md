![agent-career-kit](docs/assets/agent-career-kit-social-preview.png)

# agent-career-kit

**A local-first, privacy-hardened AI career workspace for every profession.**

Whether you are a registered nurse, CPA, teacher, product designer, operations supervisor, recent graduate, or software engineer, `agent-career-kit` turns your favorite AI coding or desktop assistant into a warm, organized **Career Partner** — with zero cloud lock-in, zero fabricated resume claims, and all personal data stored strictly on your own computer.

---

## Two-Door Quick Start

### Door 1: For Everyone — No Coding or Terminal Required (2 Mins)

1. **Get your private copy:**
   - Click **Code -> Download ZIP** and unzip it anywhere on your computer *(100% local — no Git needed)*, **OR**
   - Click **Use this template** on GitHub and set your new repository to **Private**.
2. **Open the folder** in any AI assistant you already use (Claude Code, Cursor, Windsurf, Antigravity, Gemini CLI, Codex, etc.).
3. **Say:**
   > *"Start my career setup"*
   *(Optional: drag and drop your existing `.docx` or `.pdf` resume right into the chat.)*

Your assistant will guide you through a friendly, plain-English conversation — no jargon, no manual JSON editing, and no terminal commands required.

---

### Door 2: For Developers & Power Users

```bash
# 1. Create a PRIVATE repo from this template and clone it locally
git clone <your-private-repo-url>
cd agent-career-kit

# 2. Verify environment, auto-wire .githooks/pre-commit, and generate desktop launchers
python scripts/doctor.py --create-launchers

# 3. Launch the local Career Tracker dashboard
python dashboard.py
```

**Optional power-user integrations** (none are required for core workflows):
- `rendercv` — Typst/LaTeX-grade CV typography alongside the built-in zero-install browser PDF renderer
- `python-jobspy` — Multi-board job search aggregation
- `himalaya` — Local CLI email triage for recruiter alerts and interview confirmations
- `agent-browser` — Assisted portal form filling (always with `confirm_before_submit` and zero CAPTCHA bypass)

---

## What's Inside

### 1. Built for 8 Universal Career Archetypes
No more "please link your GitHub" when you're a clinical nurse or corporate accountant. `domains/archetypes.json` adapts questions, links, schedule boundaries, and CV section order across:
- **Healthcare, Nursing & Clinical Practice** (`healthcare_clinical`)
- **Finance, Accounting, Legal & Corporate Operations** (`finance_legal_corporate`)
- **Sales, Marketing, Communications & Growth** (`sales_marketing_growth`)
- **Creative, Design, Architecture & Media** (`creative_design_media`)
- **Operations, Supply Chain, Trades & Industrial Engineering** (`operations_industrial_engineering`)
- **Education, Academia, Research & Nonprofit** (`education_academia_nonprofit`)
- **Early Career, Students, Career Changers & Generalists** (`early_career_generalist`)
- **Software, Data, Cloud & AI Engineering** (`software_data_ai`)

### 2. Regional Locale Awareness (`locales/`)
Built-in norms for **Global/Remote** (`global.json`), **United States** (`us.json`), **UK & EU** (`uk_eu.json`), and **MENA & KSA** (`mena_ksa.json`) — including paper size (`Letter` vs `A4`), photo policies (`discouraged` vs `optional`), workweek (`Mon–Fri` vs `Sun–Thu`), monthly vs annual/hourly compensation, notice periods, and full **Arabic RTL** CV support.

### 3. Guided 12-Phase Career Interview
Instead of a cold form, the onboarding interview captures your verified history, licenses, schedule/shift boundaries, compensation floors, target roles, and reusable screening answers — storing everything cleanly as **Tier 1 User-Verified Truth** so tailored resumes never fabricate a single fact.

### 4. One-Command Local Dashboard (`python dashboard.py`)
Track every application, fit score (`1–5`), interview stage, and follow-up date locally in your browser. Running `scripts/doctor.py` also generates double-click desktop launchers (`Open Career Tracker.bat` on Windows, `Open Career Tracker.command` on macOS/Linux).

### 5. Zero-Install CV Builder
Generate clean, ATS-friendly tailored resumes and cover letters using your system's existing Chrome, Edge, or Chromium browser for crisp PDF export — with zero paid SaaS subscriptions or third-party cloud uploads.

### 6. Three-Channel Job Discovery & "Drop Any Lead"
1. **Drop any lead in chat** — paste a URL, forward a recruiter email, or drop a WhatsApp job flyer screenshot for instant `1–5` fit scoring, duplicate checking, and application prep.
2. **Direct employer portals** — keep your favorite Workday, Greenhouse, Ashby, SmartRecruiters, or regional portals organized in `private/portals.json`.
3. **Optional automated discovery** — plug in `python-jobspy` or `himalaya` when you want scheduled sweeps.

### 7. Three-Layer Privacy Fortress
Your personal data stays on your machine by design:
1. **`.gitignore` Isolation:** Everything inside `private/` (plus personal `.pdf`, `.docx`, `.env*`, and browser cookies) is ignored by default.
2. **Cross-Platform Pre-Commit Guard (`.githooks/pre-commit`):** Automatically blocks accidental staging of `private/` files, personal resumes, real email addresses, phone numbers, or API keys.
3. **Automatic Health & Remote Guard (`scripts/doctor.py`):** Works cleanly in **Local-Only Mode** (downloaded ZIP) or **Git Protected Mode** (auto-wires `.githooks` and warns loudly if a remote repository is detected).

---

## Explore Cross-Industry Examples

See how the workspace adapts across completely different professions using 100% synthetic data:
- [`examples/nurse_clinical/`](examples/nurse_clinical/) — Registered Nurse (US locale, 3x12h day-shift boundaries, no photo/GitHub, Workday hospital portals)
- [`examples/accountant_corporate/`](examples/accountant_corporate/) — CPA Financial Manager (MENA/KSA locale, Sun–Thu workweek, bilingual EN/AR RTL CV, monthly SAR, SAP/IFRS boundaries)
- [`examples/software_engineer/`](examples/software_engineer/) — Senior Backend/Platform Engineer (Global remote locale, 2 CV tracks `TRK-BE` / `TRK-PL`, GitHub, Greenhouse/Ashby)

---

## Universal Multi-Agent Compatibility

`AGENTS.md` is the single source of truth, with lightweight shims for every major AI assistant:
- `AGENTS.md` (Canonical SSOT)
- `CLAUDE.md` (Claude Code)
- `GEMINI.md` (Gemini CLI / Antigravity)
- `.cursor/rules/career-os.mdc` (Cursor)
- `.windsurf/rules/career-os.md` (Windsurf)

---

## License

MIT License — see [`LICENSE`](LICENSE).
