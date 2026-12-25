# Private Career Workspace (Local Only)

Everything you create in this folder stays **100% on your computer**.

This folder is protected by two local safeguards:
1. **`.gitignore`** ignores every file inside `private/` except `.gitkeep` and this `README.md`.
2. **`.githooks/pre-commit`** blocks accidental commits of anything in `private/`, personal `.pdf`/`.docx` resumes, real email addresses, phone numbers, or API keys.

## What Lives Here

Once you start your career setup, your assistant will store your local working files here, such as:
- `profile.json` — your verified career history, credentials, skills, and achievements
- `preferences.json` — your target roles, schedule boundaries, salary targets, and locale settings
- `learned-answers.json` — reusable answers to recurring application questions
- `tracker.csv` — your live application tracker
- `portals.json` — your saved job boards and employer portals
- `applications/` and `resumes/` — tailored CVs, cover letters, and role-specific packs

> Never force-add (`git add -f`) files from this directory, and if you host this repository on GitHub, always set the repository visibility to **Private**.
