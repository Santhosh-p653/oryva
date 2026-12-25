# frontend/src/app/read
Purpose: Reading routes (signed-in users).
Contents:
- `page.tsx`: `/read`, the passage picker (language and mode).
- `[id]/page.tsx`: `/read/{passage id}?mode=paragraph|rsvp`, runs one reading session. Uses a Suspense boundary for `useSearchParams`.
Status: Done (Phase 2). Last updated: 2026-12-25, Phase 2.
