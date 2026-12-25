---
name: inbox-triage
description: Performs provider-agnostic, read-only inbox triage across Gmail, Outlook, Yahoo, iCloud, or IMAP, classifying job-search emails into 5 buckets and keeping the application tracker accurately updated.
---

# Inbox Triage

Scan the user's job-search inbox cleanly without altering mail, surface urgent human replies first, and keep `private/tracker.csv` rigorously truthful.

## Core Rules

1. **Provider-Agnostic:** Works with **Gmail, Outlook/Microsoft 365, Yahoo, iCloud, or any custom IMAP account** using whichever read-only tool is configured (`himalaya`, `gmail` CLI, or an email MCP server).
2. **Strict Read-Only Mail Discipline:** Never send replies, delete messages, archive without asking, or click external unsubscribe links. Only read messages and update local tracker records.
3. **Invisible Plumbing:** Present a calm, scannable plain-English digest leading with what needs the user's attention today. Never dump raw IMAP headers, MIME bodies, or CSV diffs.
4. **Zero Status Inflation:** An automated "Thank you for applying" receipt is **NOT** a screen or interview. Keep funnel metrics honest.

---

## 5-Bucket Classification

Inspect recent job-related messages since the last triage cursor and sort every message into exactly one bucket:

### Bucket 1 — Urgent HR / Interview / Assessment *(Act First)*
- Human recruiter or hiring-manager emails
- Interview invitations, scheduling links, or availability requests
- Skills assessments, clinical/case tests, or document/license verification requests
- **Tracker Action:** Update the matching row in `private/tracker.csv` to `Screening` (async screen/assessment/recruiter email) or `Calls` (scheduled live phone/video/onsite interview), with date and concise note.
- **User Output:** Highlight at the very top with sender, company, role, deadline, and suggested next step (offer to draft a reply or run `interview-prep`).

### Bucket 2 — 1-Click ATS Verification Codes & Magic Links
- One-time passcodes, email-verification links, or portal activation emails triggered during an active application.
- **Action:** Surface immediately if an application is waiting on it; ignore silently if already expired/used.

### Bucket 3 — Employer Profile Views & Automated Receipts *(Notes-Only)*
- "Application received" auto-responders
- "Your application is under review" automated status pings
- LinkedIn/ATS employer profile views or talent-pool newsletters
- **Tracker Action:** Append a brief dated note if helpful, but keep status strictly as **`Submitted`**. Never promote automated receipts to `Screening`.

### Bucket 4 — Optional Surveys & Job Alerts
- Candidate experience surveys, automated job digests, and marketing emails.
- **Action:** Do not clutter the urgent list. If a job alert contains a strong unapplied match, optionally pass it to `job-scout` as a Channel 3 lead.

### Bucket 5 — Unambiguous Rejections
- Clear, explicit rejections ("we have decided not to move forward", "the position has been filled", "we will not be progressing your application").
- **Precision Matching Rule:** Match on **both company AND role** (plus requisition ID if present). Never mark Role B as rejected because Role A at the same employer sent a rejection.
- **Tracker Action:** Update the exact matching row in `private/tracker.csv` to `Rejected` with the rejection date and brief note.

---

## Accurate Funnel State Discipline

Use these exact, mutually exclusive statuses in `private/tracker.csv`:

| Status | Meaning |
|---|---|
| `Submitted` | Application sent (with or without automated receipt). No human response yet. |
| `Screening` | Real human recruiter outreach, active questionnaire/assessment, or credential check. |
| `Calls` | Scheduled or completed live interview (phone, video, panel, or onsite). |
| `No Reply After Screen` | Real human screen/interview happened, followed by prolonged silence past the follow-up window. |
| `Rejected` | Unambiguous rejection received for that specific role. |

Update `private/tracker.csv` cleanly (via `scripts/career_ops.py` when updating status/notes) and verify no rows were corrupted or duplicated.

---

## Digest Format (User-Facing)

Keep the report brief, warm, and actionable:
1. **Needs Your Action Today (Bucket 1):** Bullet list with Company — Role, what they asked for, deadline, and recommended next step.
2. **Active Codes / Links (Bucket 2):** Only if currently needed.
3. **Tracker Updates Applied:** Clean count of new rejections recorded (`Rejected`), screens/interviews logged (`Screening` / `Calls`), and receipts noted (`Submitted`).
4. **Offer Next Step:** e.g., "Want me to build an interview prep pack for [Company] or draft a quick reply with your availability?"
