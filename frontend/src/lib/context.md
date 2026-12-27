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
- `site.ts`: site URL from `NEXT_PUBLIC_SITE_URL`, public and private paths, session cookie name, safe `?next=` paths.
- `seo.ts`: root and per-page metadata, `PRIVATE_ROBOTS`, `jsonLd()` escaping.
- `crawl.ts`: robots.txt rules and sitemap entries.
- `structuredData.ts`: JSON-LD for the home page (WebApplication, FAQPage) and the library (CollectionPage, ItemList).
- `siteContent.ts`: public page copy: use cases, steps, measures, Sarvam services, FAQ.
- `library.ts`: library shapes, English word count (ADR-002), length tags, anchors. `libraryData.ts`: reads `content/curated/passages.json` (server only).
- `estimate.ts`: estimated reading time (words / target WPM).
- `nextStep.ts`: dashboard next step, recent sessions, comparable reading and percent change.
- `shortcuts.ts`: reading shortcuts (Space, arrow keys) and pace steps.
- `seo.test.ts`, `ux.test.ts`: metadata, noindex, robots, sitemap, JSON-LD, next step, estimate, shortcuts, library helpers.
Depends on: nothing outside the browser, except `libraryData.ts` (Node file system at build time).
Used by: `src/components`, `src/app`.
Rules: Ranges mirror `backend/app/schemas.py`; the server is the authority.
Status: Phases 1 to 5 and the Sarvam product clients built.
Last updated: 2026-12-27.
