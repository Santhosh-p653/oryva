# frontend/src/app/calibrate
Purpose: `/calibrate?language=en|ta` route (signed-in users).
Contents: `page.tsx`: picks the language from the query or the saved preference, renders `CalibrationStart`. Suspense boundary for `useSearchParams`.
Status: Done (Phase 3). Last updated: 2026-12-25, Phase 3.
