# frontend/src/app
Purpose: Next.js routes, metadata and global styles.
Contents:
- `layout.tsx`: root layout, Inter through `next/font`, skip link to `#content`, root metadata (`lib/seo.ts`).
- `globals.css`: design tokens (from `docs/design-guide.md`) and all component styles.
- `page.tsx`: public home page with FAQ and JSON-LD.
- `library/page.tsx`: public passage library (English), filters from the query string, JSON-LD.
- `privacy/page.tsx`: public privacy page.
- `robots.ts`, `sitemap.ts`: from `lib/crawl.ts`.
- `opengraph-image.tsx`: share image (`next/og`). `icon.svg`: site icon.
- `login/`, `register/`: sign-in pages in the public frame, noindex. Login returns to `?next=` when it is a safe path.
- `dashboard/`, `read/` (with `[id]/`), `calibrate/`, `activities/[sessionId]/`, `tools/scan/`, `settings/`, `onboarding/`: private routes. Each folder has a `layout.tsx` with its title and `noindex, nofollow`.
Depends on: `src/components`, `src/lib`, `content/curated/passages.json` (library, at build time).
Used by: Next.js router.
Rules: Pages stay thin; logic lives in components. SEO details: `docs/seo.md`.
Status: Frontend UX and SEO pass, 2026-12-27.
Last updated: 2026-12-27.
