# frontend/src/lib
Purpose: Non-UI helpers.
Contents:
- `api.ts`: fetch wrapper for `/api`; cookie sessions only.
- `settings.ts`: settings types, the 11 supported languages (`LANGUAGES`, names, labels, `isLanguage`), defaults, ranges, font stacks for every script, sample text per language, preview style.
- `validation.ts`: email and password checks.
- `contrast.ts`: token pairs and WCAG contrast ratio.
- `reading.ts`: `ActiveTimer` (pause-aware, injectable clock), RSVP interval, duration format.
- `lib.test.ts`: validation, contrast and preview tests.
Depends on: nothing outside the browser.
Used by: `src/components`, `src/app`.
Rules: Ranges mirror `backend/app/schemas.py`; the server is the authority.
Status: In progress (Phase 1).
Last updated: 2026-12-25, Phase 1.
