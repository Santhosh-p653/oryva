# frontend/src/app/tools/scan
Purpose: `/tools/scan` route for stateless Document AI text extraction and Transliterate script conversion.
Contents:
- `layout.tsx`: page title and `noindex, nofollow` metadata.
- `page.tsx`: renders `ScanTransliterateTool` inside `RequireAuth`.
Depends on: `src/components/ScanTransliterateTool.tsx`, `src/components/RequireAuth.tsx`, `src/lib/seo.ts`.
Used by: Next.js router.
Rules: Thin page; logic lives in `ScanTransliterateTool.tsx`.
Status: Built (`feat/transliterate`, 2026-12-27). Tests not run (skipped at user request).
Last updated: 2026-12-27.
