# frontend/src/lib
Purpose: Non-UI helpers.
Contents:
- `api.ts`: fetch wrapper for `/api`; cookie sessions only.
- `settings.ts`: settings types, the 11 supported languages (`LANGUAGES`, names, labels, `isLanguage`), defaults, ranges, font stacks for every script, sample text per language, preview style.
- `validation.ts`: email and password checks.
- `contrast.ts`: token pairs and WCAG contrast ratio.
- `reading.ts`: `ActiveTimer` (pause-aware, injectable clock), RSVP interval, duration format.
- `activities.ts`: types and client for the Phase 5 activity routes, and the audio types the backend accepts for a clip.
- `aiProducts.ts`: client for the listening, translation, oral-reading, AI-drafted-question and usage routes.
- `lib.test.ts`: validation, contrast, preview and language-list tests.
Depends on: nothing outside the browser.
Used by: `src/components`, `src/app`.
Rules: Ranges mirror `backend/app/schemas.py`; the server is the authority.
Status: Phases 1 to 5 and the Sarvam product clients built.
Last updated: 2026-12-27.
