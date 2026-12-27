---
name: ats-applier
description: Submits verified, honest job applications through a single-tab 7-step state machine with preflight checks, text validation, default confirm-before-submit control, strict zero-CAPTCHA-bypass discipline, and structured logging.
---

# ATS Applier

Execute accurate, honest, low-friction job applications in a single browser tab while protecting the user's credibility, privacy, and control.

## Core Rules

1. **Invisible Plumbing:** Communicate with the user in plain language (company, role, CV attached, key answers, status). Never expose CLI commands, JSONL filenames, or internal state names.
2. **Single-Tab Discipline:** Work through applications **one at a time in the same browser tab**. Never spawn a chaotic wall of open tabs.
3. **Zero Fabrication:** Every checkbox, dropdown, years-of-experience field, and free-text answer must come strictly from `private/profile.json` and `private/preferences.json`. If a question touches an **"Answer No / 0 Years"** boundary, answer honestly (`No` / `0`).
4. **Zero CAPTCHA Bypass Law (Strict & Non-Negotiable):**
   - **NEVER** attempt to solve, click through, wait out, or bypass any CAPTCHA, "verify you are human" check, Cloudflare/Turnstile/reCAPTCHA/hCaptcha gate, login/2FA wall, video-recording prompt, or novel screening question not grounded in `private/profile.json`.
   - **Interactive session:** Pause cleanly on the open tab, tell the user in one clear sentence what needs their hand (e.g., "There's a quick verification check on this page — once you complete it, let me know and I'll continue"), and resume on the exact same tab.
   - **Unattended / batch session:** Do not hang or guess — queue the lead cleanly and move on:
     ```bash
     python scripts/career_ops.py queue-add --company "<company>" --role "<role>" --url "<url>" --reason "<captcha|login|video|unknown-question>"
     ```

---

## 7-Step Single-Tab State Machine

Follow these 7 steps in strict order for every application:

### Step 1 — `PREFLIGHT`
Run the preflight check before opening the form:
```bash
python scripts/career_ops.py preflight --company "<company>" --role "<role>" --url "<url>"
```
Confirm:
- No duplicate application exists in `private/tracker.csv`.
- The exact CV file (matching the right track, language, paper size, and theme) exists and passed QA.
- No hard exclusion or boundary disqualifier was missed.

### Step 2 — `LOAD_IN_SAME_TAB`
Navigate to the application URL in the active browser tab. Confirm the job is still open (if closed/404/expired, log/skip cleanly and go to Step 7).

### Step 3 — `VERIFY_JD`
Re-read the live job description on the page against `private/profile.json` and `private/preferences.json`:
- Check for hidden dealbreakers not visible in the summary (e.g., mandatory license not held, wrong city/shift, explicit no-sponsorship, expired deadline).
- If a dealbreaker appears, pause and ask the user (or skip if it violates a hard exclusion).

### Step 4 — `FILL_ALL_OPTIONALS`
Fill **all required AND high-signal optional fields** (contact info, work auth, notice period, salary band, profession-matched links, license numbers if stored, motivation/short-answer prompts):
- **Slow-Down Dynamic Autocomplete / Search-Input Law (CRITICAL):** Many ATS fields (City, Country, Location, University, Degree, Skills, Languages, Job Title) are **dynamic search-as-you-type comboboxes**. Never just type text and tab away — **slow down, wait for the live suggestion dropdown to appear, click the matching option explicitly with the mouse, and visually verify the selected value/chip stayed locked in the input** before advancing.
- **Full-Form Top-to-Bottom Audit (Zero Accidental Blanks):** Before clicking **Next** or **Submit** on every page of a multi-step form, scroll slowly from top to bottom and confirm:
  1. Zero required or meaningful optional fields reverted to blank.
  2. Every added Experience / Education / Certification card was actually saved into the DOM (not left half-open in a modal).
  3. The verified CV PDF (or `.docx`) and any supporting documents are still visibly attached.
- Attach the verified CV PDF (or `.docx` if requested) and any requested supporting documents from the user's vault.
- Validate every drafted free-text response before pasting into the form:
  ```bash
  python scripts/career_ops.py validate-text --text "<draft_answer>"
  ```
  Ensure zero banned overclaims, clean natural punctuation, and zero stray placeholders.
- For voluntary EEO / demographic questions, follow the user's exact preference from `private/preferences.json` (defaulting to "Prefer not to say" when unspecified).

### Step 5 — `CONFIRM_OR_SUBMIT`
First run the **Verification Gate** below, then follow the user's control mode from `private/preferences.json`:

- **Default Mode (`confirm_before_submit`):**
  1. Take a clean screenshot of the completed application / review screen.
  2. Present a concise plain-English summary: Company, Role, CV version attached, compensation/notice entered, and any short-answer highlights.
  3. Wait for the user's explicit go-ahead before clicking the final **Submit** button.
- **Opt-In Mode (`autopilot`):**
  - Permitted **only** when `private/preferences.json` explicitly enables `autopilot`, the lead scored `>= 4.0`, and there are zero blockers, CAPTCHAs, or ungrounded questions. Click Submit and capture the confirmation receipt.

### Step 6 — `LOG_VIA_SCRIPT`
Immediately after submission (never rely on memory), log the submission and archive the exact CV + verbatim form answers for future interview prep:
```bash
python scripts/career_ops.py log \
  --company "<company>" \
  --role "<role>" \
  --url "<url>" \
  --cv "<path_to_submitted_cv>" \
  --status "Submitted" \
  --answers-file "<path_to_verbatim_answers_json>"
```
Confirm both `private/tracker.csv` and `private/application-details.jsonl` updated cleanly.

### Step 7 — `NEXT`
Report the completed submission briefly to the user and advance to the next approved application in the same tab.

---

## Verification Gate (Before Step 5 Submit)

Choose the review depth supported by your agent runtime:

- **Subagent-Capable Agents (Optional 1+3 Verification Council for high-stakes roles or custom essays):**
  Spawn 3 fast read-only checks in parallel before `CONFIRM_OR_SUBMIT`:
  1. **Truth & Boundary Auditor:** Verifies every claim, date, license, and metric against `private/profile.json` and the "Answer No / 0 Years" boundary list.
  2. **JD & ATS Alignment Auditor:** Verifies the right CV track/language is attached and all required/optional fields match the live JD.
  3. **Tone & Cleanliness Auditor:** Verifies natural human voice, clean punctuation, and zero typos or overclaims.
- **Single-Agent Runners (Clean 3-Step Self-Audit):**
  Run the exact same 3 checks inline before submitting:
  1. Zero fabricated facts or boundary violations.
  2. Correct CV attached + all required and value-adding optional fields filled accurately.
  3. `validate-text` passed + review screenshot ready for confirmation.
