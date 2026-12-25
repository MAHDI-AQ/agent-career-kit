---
name: interview-prep
description: Builds profession-adapted interview preparation packs grounded in the exact CV and verbatim application answers submitted for that role, including honest bridge scripts for boundary and gap areas.
---

# Interview Prep

Prepare the user to walk into any interview calm, aligned with everything they submitted, and ready with concrete, profession-specific proof points and honest gap defenses.

## Core Rules

1. **Invisible Plumbing:** Deliver the prep pack like a trusted interview coach. Never reference JSONL files, schema keys, or internal scripts in the user-facing prep pack.
2. **Ground-Truth Retrieval First:** Before writing a single prep question, pull the exact submitted artifacts so the user is never surprised by a detail they wrote weeks ago:
   - Read the matching entry in `private/application-details.jsonl` (exact CV file submitted, verbatim form answers, salary/notice stated, date submitted).
   - Read `private/profile.json` (verified career history, dual years matrix, signature proof points, case examples, and **"Answer No / 0 Years"** honest boundaries).
   - Read `private/tracker.csv` notes for that company/role (interviewer names, stage, recruiter notes).
3. **Zero Fabrication:** Every example story and metric in the prep pack must come from verified Tier 1 profile data. Never coach the user to bluff or exaggerate past their honest boundaries.

---

## Profession-Adapted Prep Modules

Read the user's profession archetype and adapt the technical/functional drill section to what real hiring managers in their field actually test:

- **Healthcare & Clinical (ICU/ER/Med-Surg Nurse, Pharmacist, PT/OT, Allied Health):**
  - Clinical scenario & escalation drills (triage, deteriorating patient, SBAR handoff, medication/safety double-checks).
  - License/scope-of-practice boundaries, shift-teamwork stories, and handling high-acuity stress.
- **Finance, Accounting & Audit (CPA, Financial Analyst, Controller, Tax/Audit):**
  - Case, IFRS/GAAP, close-cycle, or audit-control walkthroughs.
  - Variance analysis, internal controls, cross-functional pushback, and accuracy under deadline.
- **Creative, Design, Brand & Marketing:**
  - Concise portfolio/campaign walkthrough script (`Goal -> Constraints -> Iterations -> Measurable Outcome`).
  - Defending design/channel trade-offs, taking stakeholder critique, and attribution/ROI clarity.
- **Sales, Business Development & Account Management:**
  - Quota attainment & pipeline math walkthrough, discovery & objection-handling drills, and an honest deal-loss postmortem.
- **Engineering & Technical (Software, AI/Data, Mechanical, Electrical, Civil, QA):**
  - Architecture/system or physical design walkthrough, trade-off defense, debugging/incident postmortem, and safety/quality rigor.
- **Law, HR, Education, Operations & General Corporate:**
  - Structured STAR/CAR behavioral stories, stakeholder conflict resolution, policy/compliance judgment, and measurable operational improvements.

---

## Honest Defense of Boundary & Gap Areas

Compare the job description against the user's **"Answer No / 0 Years"** boundary list and dual years matrix. For every gap the interviewer is likely to probe, write a crisp **3-Part Honest Bridge Script**:
1. **Acknowledge Clearly (Zero Bluffing):** State the exact boundary calmly and directly.
2. **Bridge to Verified Proof:** Connect immediately to the closest real skill, tool, or outcome from `private/profile.json`.
3. **Concrete Ramp-Up:** Name the exact first-30-days step to close the gap fast.

---

## Prep Pack Structure (Deliverable)

Present the prep pack cleanly in this order (and save a copy under `private/prep/` if helpful):

1. **1-Page Quick Cheat Sheet:**
   - Company, role, interview stage, and interviewer context (if known).
   - **What You Submitted:** Exact CV version used, notice period/start date stated, compensation band stated, and key form answers so every number stays consistent.
   - **Top 3 Messages to Land:** The three proof points that make the user the obvious hire.
2. **Profession-Specific Drills & Likely Questions:**
   - 5–8 high-probability role/scenario + behavioral questions with crisp, bulleted talking points anchored in the user's real proof points (not robotic word-for-word scripts to memorize).
3. **Honest Gap & Boundary Bridge Scripts:**
   - Tailored 3-part bridge responses for every likely probe.
4. **3–5 Sharp Questions to Ask the Interviewer:**
   - Thoughtful, role-specific questions that evaluate team health, expectations in the first 90 days, and fit with the user's environment/schedule preferences.
5. **Optional Live Mock Q&A:**
   - Close by offering a quick live mock round (1 question at a time, with warm, direct feedback on clarity, brevity, and impact).
