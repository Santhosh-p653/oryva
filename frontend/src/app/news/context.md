# frontend/src/app/news
Purpose: Public Daily Newspaper RSS reader page (`/news`).
Contents:
- `page.tsx`: SEO metadata (`publicPageMetadata("news")`) and `PublicShell` wrapping `DailyNewsReader`.
Depends on: `src/components/DailyNewsReader.tsx`, `src/components/PublicShell.tsx`, `src/lib/seo.ts`.
Used by: visitors, search engines, nav links in `AppShell` and `PublicShell`.
Rules: Publicly indexable; displays only headlines/short summaries from the last 48 hours with publisher attribution links.
Status: Built and tested against mocks (2026-12-28).
Last updated: 2026-12-28.
