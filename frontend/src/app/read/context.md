# frontend/src/app/read
Purpose: Reading routes (signed-in users).
Contents:
- `layout.tsx`: title "Read", noindex and nofollow.
- `page.tsx`: `/read`, the passage picker (language, mode, cards with word count and estimated time).
- `[id]/page.tsx`: `/read/{passage id}?mode=paragraph|rsvp|oral`, runs one reading session in focus mode. OralReading loads with `next/dynamic` only for `mode=oral`. Uses a Suspense boundary for `useSearchParams`.
Status: Done (Phase 2); frontend UX pass 2026-12-27.
Last updated: 2026-12-27.
