# frontend/src/app/library
Purpose: Public passage library at `/library`.
Contents: `page.tsx` (prerendered list of English passages from `content/curated/passages.json`, filters from the query string via `components/LibraryBrowser.tsx`, CollectionPage JSON-LD, canonical `/library`).
Depends on: `src/lib/libraryData.ts`, `src/lib/library.ts`, `src/lib/structuredData.ts`.
Used by: visitors and search engines. See `docs/seo.md`.
Status: Built 2026-12-27. Topic and level tags wait for data.
Last updated: 2026-12-27.
