# SEO and public pages

> Live domain configured at **[https://oryva.duckdns.org](https://oryva.duckdns.org)** (`43.205.196.236`, 2026-12-28). English only on the public pages; the app itself keeps all 11 languages.

## URL map

| URL | Indexed | Built from | Target reader and use case |
|---|---|---|---|
| `/` | Yes | `frontend/src/app/page.tsx`, copy in `src/lib/siteContent.ts` | Students and exam aspirants (comprehension practice), professionals (reading speed with understanding), researchers (measuring reading habits) |
| `/library` | Yes | `src/app/library/page.tsx`, data from `content/curated/passages.json` at build time | Readers looking for short public-domain passages with word counts and reading times |
| `/news` | Yes | `src/app/news/page.tsx`, `GET /api/news/daily` (public RSS) | Readers looking for today and yesterday's headlines with highlighted vocabulary |
| `/privacy` | Yes | `src/app/privacy/page.tsx` | Anyone checking what is stored and what goes to Sarvam AI |
| `/library?length=…&source=…` | Canonical is `/library` | Same page; filters are applied in the browser | Filtered views of the same list, not separate pages |
| `/library#<slug>` | Part of `/library` | Anchor from the title, for example `#lion-and-the-mouse` | Links to one passage |

There are no pages per tag or per passage, on purpose.

Library tags: **length** (short under 200 words, medium 200 to 399, long 400 or more) and **source**. **Topic and level are not shown**, because `passages.json` has no such fields. TODO(owner): add `topic` and `level` to the passage data, then add them as filters.

## Not indexed

Every route below exports `robots: { index: false, follow: false }` from its `layout.tsx` (or page, for login and register), via `privatePageMetadata` in `src/lib/seo.ts`:

`/dashboard`, `/read` (and `/read/[id]`), `/calibrate`, `/activities/[sessionId]`, `/tools/scan`, `/settings`, `/onboarding`, `/login`, `/register`.

`robots.txt` (`src/app/robots.ts`) allows `/`, `/library`, `/news`, and `/privacy` and disallows `/dashboard`, `/read`, `/calibrate`, `/activities`, `/tools`, `/settings`, `/onboarding`, and `/api/`. `/login` and `/register` are not disallowed, so crawlers can read their `noindex`. `sitemap.xml` (`src/app/sitemap.ts`) lists the four public URLs only.

`middleware.ts` sends a visitor without the session cookie from an app route to `/login?next=<path>`. It only checks that the cookie exists; the backend checks the session on every API call.

## Metadata

- `metadataBase` comes from `NEXT_PUBLIC_SITE_URL` (see `.env.example`; default `http://localhost:3000`). It is read at build time. In GitHub Actions the image build passes the repository variable `ORYVA_SITE_URL` (set to **`https://oryva.duckdns.org`**).
- Live HTTPS SEO verified (2026-12-29):
  - `https://oryva.duckdns.org/robots.txt` → `HTTP 200`
  - `https://oryva.duckdns.org/sitemap.xml` → `HTTP 200`, lists `/`, `/library`, `/news`, and `/privacy` under `https://oryva.duckdns.org/`
- **Google Search Console verification:** `meta[name="google-site-verification"]` (`GuKPTRsDJPRUIV2JJxyTN_t5JxAiPAlGEkN7QZNrlN4`) emitted via `rootMetadata().verification.google` in `frontend/src/lib/seo.ts`.
- **Google Analytics 4 (GA4):** `G-6LYW7J7CSG` loaded via `next/script` (`strategy="afterInteractive"`) in `frontend/src/app/layout.tsx` (disclosed on `/privacy`). No GTM container is used.
- Title template `%s · ORYVA`; the home page uses an absolute title.
- Each public page has its own title, description, canonical URL, Open Graph and Twitter tags.
- Share image: `src/app/opengraph-image.tsx` (`next/og`, 1200 × 630). Icon: `src/app/icon.svg`.
- JSON-LD: home page `WebApplication` and `FAQPage` (the same FAQ text as on the page); `/library` `CollectionPage` with an `ItemList` of the passages. Built in `src/lib/structuredData.ts`, escaped by `jsonLd()`.

## How to test

```bash
cd frontend
npx vitest --run src/lib/seo.test.ts src/middleware.test.ts src/components/ux.test.tsx
npm run build && npx next start -p 3100
# then, in another terminal:
curl http://localhost:3100/robots.txt
curl http://localhost:3100/sitemap.xml
curl -s http://localhost:3100/library | findstr /i "canonical ld+json"
```

Check with a real build that `/dashboard` without a cookie returns a 307 to `/login?next=%2Fdashboard`.

## Results

### First-load JS per route (`next build`, Next.js 15.5.31)

| Route | Before (master `6ff30fb`) | After |
|---|---|---|
| `/` | 106 kB | see below |
| `/activities/[sessionId]` | 115 kB | |
| `/calibrate` | 111 kB | |
| `/dashboard` | 111 kB | |
| `/login` | 108 kB | |
| `/onboarding` | 108 kB | |
| `/read` | 111 kB | |
| `/read/[id]` | 117 kB | |
| `/register` | 108 kB | |
| `/settings` | 112 kB | |
| Shared by all | 103 kB | |

### Lighthouse

Not run yet. TODO: run Lighthouse on `/`, `/library` and `/privacy` against `next start` and record performance, accessibility, best practices and SEO here.
