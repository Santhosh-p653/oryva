<div align="center">

# Oryva

### Read Faster. Understand Deeper. Remember Longer.

**An open-source reading speed and comprehension trainer for English and 10 Indian languages—with Effective WPM, personal baselines, Document AI, transliteration, and real-time voice powered by [Sarvam AI](https://www.sarvam.ai/).**

<p>
  <a href="https://oryva.duckdns.org"><img alt="Live Demo" src="https://img.shields.io/badge/Live%20Demo-oryva.duckdns.org-4F46E5?style=for-the-badge"></a>
  <a href="LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/License-Apache%202.0-4F46E5?style=for-the-badge"></a>
  <img alt="Release: v7" src="https://img.shields.io/badge/Release-v7-0F766E?style=for-the-badge">
  <img alt="Languages: 11" src="https://img.shields.io/badge/Languages-English%20%2B%2010%20Indic-4F46E5?style=for-the-badge">
  <img alt="Sarvam AI: 11 Services" src="https://img.shields.io/badge/Sarvam%20AI-11%20Services-0F766E?style=for-the-badge">
</p>

<p>
  <img alt="Next.js 15" src="https://img.shields.io/badge/Next.js-15-000000?style=flat-square&logo=nextdotjs&logoColor=white">
  <img alt="React 19" src="https://img.shields.io/badge/React-19-20232A?style=flat-square&logo=react&logoColor=61DAFB">
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-5-3178C6?style=flat-square&logo=typescript&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-Python-009688?style=flat-square&logo=fastapi&logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-SQLAlchemy%202-003B57?style=flat-square&logo=sqlite&logoColor=white">
  <img alt="Accessibility: WCAG AA" src="https://img.shields.io/badge/a11y-WCAG%20AA-4F46E5?style=flat-square">
</p>

<p>
  <a href="https://oryva.duckdns.org"><strong>Live App</strong></a> ·
  <a href="https://github.com/Santhosh-p653/oryva/releases/tag/v7">Release v7</a> ·
  <a href="#release-videos-v5">Demo Videos</a> ·
  <a href="#screenshots">Screenshots</a> ·
  <a href="#index">Index</a> ·
  <a href="#quick-start">Quick Start</a> ·
  <a href="docs/case-study.md">Case Study</a> ·
  <a href="docs/architecture.md">Architecture</a>
</p>

</div>

---

Oryva helps readers train **reading speed without sacrificing comprehension**. Instead of celebrating raw words per minute from skimming, Oryva computes **Effective WPM** (`WPM × quiz accuracy`) and compares your sessions against your own **calibrated baseline per language**.

> **Live Demo (AWS Lightsail, Mumbai):** **[https://oryva.duckdns.org](https://oryva.duckdns.org)** *(DuckDNS + Caddy automatic Let's Encrypt HTTPS; `43.205.196.236`)*

With **`v7`**, Oryva runs live over HTTPS at **[https://oryva.duckdns.org](https://oryva.duckdns.org)** (DuckDNS + Caddy), adds **no-login public browsing** (`/`, `/library`, `/news`, `/privacy`), a **Daily Newspaper RSS reader** (`/news`), **8 public-domain English Aesop fables** (38 passages, 152 MCQs total), **OLS/EMA/Z-score progress charts**, **Delete account**, **live Bulbul TTS read-aloud**, **Document AI**, **Transliterate**, **Samvaad Voice Agent**, **Content Studio (Dubbing API)**, **~80-second EN/TA release videos**, and **Fast/Full CI**—all keeping `SARVAM_API_KEY` strictly on the server.

## Release Videos (v5)

Recorded automatically in GitHub Actions with Playwright (1080p) and narrated using **Sarvam Bulbul TTS (`bulbul:v4-flash`)** across every major module:

| Track | Video (1080p MP4) | Subtitles (SRT) |
|---|---|---|
| **English (`en-IN`)** | [oryva-release-v5.mp4](https://github.com/Santhosh-p653/oryva/releases/download/v5/oryva-release-v5.mp4) (`4.19 MB`) | [oryva-release-v5.en-IN.srt](https://github.com/Santhosh-p653/oryva/releases/download/v5/oryva-release-v5.en-IN.srt) |
| **Tamil (`ta-IN`)** | [oryva-release-v5.ta-IN.mp4](https://github.com/Santhosh-p653/oryva/releases/download/v5/oryva-release-v5.ta-IN.mp4) (`3.67 MB`) | [oryva-release-v5.ta-IN.srt](https://github.com/Santhosh-p653/oryva/releases/download/v5/oryva-release-v5.ta-IN.srt) |

All assets are attached to **[Release `v5`](https://github.com/Santhosh-p653/oryva/releases/tag/v5)**.

## Screenshots

Captured automatically by [`.github/workflows/screenshots.yml`](.github/workflows/screenshots.yml) at 1440×900. Full 10-screen gallery: **[docs/screenshots/README.md](docs/screenshots/README.md)**.

| Home | Onboarding | Dashboard |
|---|---|---|
| ![Oryva Home page](docs/screenshots/01-home.png) | ![Oryva Onboarding](docs/screenshots/04-onboarding.png) | ![Oryva Dashboard](docs/screenshots/05-dashboard.png) |

| Language Switch | Tamil Reading Page | Sarvam AI Tools Hub (`/tools/scan`) |
|---|---|---|
| ![Language switch and passage picker](docs/screenshots/06-language-change.png) | ![Tamil paragraph reading page](docs/screenshots/07-reading-page.png) | ![Document AI, Transliterate, Samvaad, and Content Studio](docs/screenshots/09-ai-tools-scan.png) |

## Index

- [Release Videos (v5)](#release-videos-v5)
- [Screenshots](#screenshots)
- [Why Oryva](#why-oryva)
- [Case Study: 3 Family Feedbacks](#case-study-3-family-feedbacks)
- [Features & Status](#features--status)
- [Sarvam AI Integrations (11 Services)](#sarvam-ai-integrations-11-services)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Quick Start](#quick-start)
- [Environment Variables](#environment-variables)
- [Testing & CI](#testing--ci)
- [Known Limitations](#known-limitations)
- [Documentation](#documentation)
- [Author & License](#author--license)

---

## Why Oryva

Most speed-reading apps count only how fast your eyes move and work almost exclusively in English. Oryva fixes three core gaps ([docs/problem.md](docs/problem.md), [docs/idea.md](docs/idea.md)):

1. **Speed tied to comprehension:** **Effective WPM** = `WPM × MCQ accuracy` ([ADR-005](docs/adr/ADR-005-effective-wpm-and-baseline.md)).
2. **Fair personal baselines:** Each reader calibrates one baseline per language from 3 distinct paragraph readings—never compared across languages ([ADR-002](docs/adr/ADR-002-word-counting-and-wpm.md)).
3. **Clean, honest metrics:** Assisted readings (using translation), listening sessions, oral readings, Document AI parses, and voice conversations never inflate silent-reading WPM or baselines.

---

## Case Study: 3 Family Feedbacks

Real early feedback from family directly shaped Oryva's roadmap through **`v3.0`**. Full story: **[docs/case-study.md](docs/case-study.md)**.

| Feedback | What was built |
|---|---|
| **Grandma:** *"It took too long to load."* | **Advance page loading:** Turbopack dev mode, middleware cookie redirects, `PageSkeleton`/`SectionSkeleton` placeholders, `next/dynamic` lazy loading for heavy reader/AI modules, and `next/font` fallback tuning. |
| **Mom:** *"A voice feature would be good."* | **Full Sarvam voice stack:** Dictate spoken answers, Bulbul `bulbul:v4-flash` read-aloud, Saaras v4 batch oral reading, and the official **Sarvam Voice Agents (Samvaad)** live assistant (Tamil-first, Tanglish, English). |
| **Girlfriend:** *"Can we upload documents?"* | **Stateless Document AI + Transliterate (`/tools/scan`):** Upload PDF/PNG/JPEG/TIFF (max 5 MB) to extract text with `doc-ai/v1/job/parse`, transliterate up to 1,000 chars across 11 languages, and hand off the extracted text as context to the live Voice Agent. |

---

## Features & Status

**Status labels:**
- **Built, no AI** — works without `SARVAM_API_KEY`; covered by offline tests.
- **Tested against mocks** — wired end-to-end with real Sarvam clients; offline tests use fakes/mock transports. No live report exists in `eval/results/` yet.
- **Planned** — not started.

| Feature | Status |
|---|---|
| Auth (argon2, HttpOnly cookie sessions, Origin check, rate limits) | Built, no AI |
| Onboarding, typography comfort settings with live preview, light & dark themes | Built, no AI |
| 11 languages (English, Hindi, Bengali, Tamil, Telugu, Kannada, Malayalam, Marathi, Gujarati, Punjabi, Odia); 38 curated passages (incl. 8 public-domain English Aesop fables), 152 questions | Built, no AI |
| Paragraph mode (WPM estimate) & RSVP mode (WPM measured), pause-aware timer, focus mode, keyboard shortcuts | Built, no AI |
| Comprehension quiz, Effective WPM, 3-passage baseline calibration per language, `> 1,000 WPM` warning guard | Built, no AI |
| Public no-login SEO pages (`/`, `/library`, `/news`, `/privacy`), metadata, Open Graph, `robots.ts`, `sitemap.ts`, JSON-LD | Built, no AI |
| Daily Newspaper RSS reader (`/news` — Business, India, Science, World, vocab chips, `A−`/`A+`, 15-min cache) | Built, no AI |
| Progress Dashboard charts: OLS trend line, EMA smoothing, Z-score outlier flagging, pace guidance & language filter | Built, no AI |
| Settings → Delete account (`DELETE /api/auth/me`) & Forgot password? note on login | Built, no AI |
| Advance page loading (middleware redirect, skeletons, `next/dynamic`, `next/font`) | Built, no AI |
| Active learning: reverse outline, analogy, recall with grounded `sarvam-105b` feedback (no numeric score) | Tested against mocks |
| Spoken answers (Dictate `/v2/dictate`) | Tested against mocks |
| Listen to passages or feedback (Bulbul `bulbul:v4-flash`) | Live verified (`v7`) |
| Sentence & feedback translation (Mayura `mayura:v1`; marks reading `assisted`) | Tested against mocks |
| Oral reading of whole passages (Saaras v4 batch `saaras:v4`, word-level alignment & Oral WPM) | Tested against mocks |
| AI-drafted quiz questions checked by evidence + Prism (`UNREVIEWED`) | Tested against mocks |
| **Document AI Parse** (`/tools/scan`, PDF/PNG/JPEG/TIFF, max 5 MB, stateless) | Tested against mocks |
| **Transliterate** (`/tools/scan`, up to 1,000 chars across 11 languages) | Tested against mocks |
| **Sarvam Voice Agent (Samvaad)** (`/tools/scan`, official browser SDK + server-side signed-URL proxy) | Tested against mocks *(live `401`, deferred)* |
| **Content Studio / Dubbing API** (`/tools/scan`, stateless upload & status poll across 12 languages incl. Odia `or-IN` & Assamese `as-IN`) | Tested against mocks |
| **Sarvam Cowork** (GitHub OAuth workspace connector for `Santhosh-p653/oryva`; external workflow tool, not an in-app runtime API) | Connected externally |
| Per-user `ai_usage` table & daily AI rupee budget (`ORYVA_AI_DAILY_BUDGET_INR`, default ₹5) | Tested against mocks |
| Guided pace (Phase 6) | Planned |

---

## Sarvam AI Integrations (11 Services)

Only [backend/app/config.py](backend/app/config.py) reads `SARVAM_API_KEY`, and only [backend/app/ai/sarvam/](backend/app/ai/sarvam/context.md) calls Sarvam.

| # | Product / Model | Endpoint | Where used |
|---|---|---|---|
| 1 | **Token Factory Chat** (`sarvam-105b`) | `POST /v2/chat/completions` | Active-learning feedback, key ideas, question drafting |
| 2 | **Open-weight Chat** (`glm5.3-flash`, `deepseekv4.1-flash-1214`) | `POST /v2/chat/completions` | Optional secondary question drafting (gated by eval) |
| 3 | **Sarvam Prism** (`sarvam-prism`) | `POST /v2/systemone` | Answer screening & drafted-question answerability (`P(yes) >= 0.9`) |
| 4 | **Dictate** | `POST /v2/dictate` | Short spoken answers in active learning |
| 5 | **Saaras v4 Batch STT** (`saaras:v4`, verbatim) | Batch job API | Oral reading transcripts & Oral WPM alignment |
| 6 | **Bulbul TTS** (`bulbul:v4-flash`) | `POST /text-to-speech` | Read-aloud passages/feedback & live release-video EN/TA narration (`v4`, `v5`) |
| 7 | **Mayura Translate** (`mayura:v1`) | `POST /translate` | Sentence/feedback translation (marks reading `assisted`) |
| 8 | **Transliterate** | `POST /transliterate` | Script conversion on `/tools/scan` (≤1,000 chars) |
| 9 | **Document AI Parse** | `POST /doc-ai/v1/job/parse` | PDF/image text extraction on `/tools/scan` (≤5 MB) |
| 10 | **Voice Agents (Samvaad)** (`@sarvam/voice-agents-sdk`) | Signed-URL proxy `/api/sarvam/` | Real-time Tamil/Tanglish/English voice assistant on `/tools/scan` |
| 11 | **Content Studio / Dubbing** (`client.dubbing`) | `POST /dubbing/jobs` | Stateless dubbing tool on `/tools/scan` & `scripts/dub_demo_video.py` (12 languages, Odia `or-IN`) |

*External workspace integration:* **Sarvam Cowork** is connected to `Santhosh-p653/oryva` via GitHub OAuth for repo/docs workflows (separate from the in-app runtime APIs above).

*(Live runs confirmed: `sarvam-105b` chat via owner verify scripts on 2026-12-26, and **Bulbul TTS `bulbul:v4-flash`** EN+TA narration live in GitHub Actions on `v4`/`v5` plus live read-aloud on `https://oryva.duckdns.org` after `8fed40a`. Samvaad Voice Agent currently returns upstream HTTP `401` in production and is deferred for a dashboard key/org check. The other services await live owner verification.)*

---

## Architecture

```mermaid
flowchart LR
    U([Browser]) --> FE["Next.js 15 frontend\n(middleware, skeletons, dynamic chunks)"]
    FE -- "/api/* same-origin" --> API["FastAPI backend\n(main.py, ai_features.py, active_learning/)"]
    API --> CORE["text_metrics.py · quiz.py · oral_reading.py · ai_usage.py"]
    API --> DB[(SQLite / SQLAlchemy + Alembic)]
    API --> SV["backend/app/ai/sarvam/"]
    CFG["config.py\n(only key reader)"] --> SV
    SV -. "HTTPS / signed WSS URL" .-> S[(Sarvam AI APIs)]
```

Full diagrams, sequence flows, and security boundaries: **[docs/architecture.md](docs/architecture.md)**.

---

## Tech Stack

| Layer | Stack |
|---|---|
| Frontend | Next.js 15, React 19, TypeScript, plain CSS, `lucide-react`, `@sarvam/voice-agents-sdk` (`^0.0.42`) |
| Backend | Python 3.10+, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, `httpx`, `argon2-cffi`, `regex`, `sarvamai` (`0.1.52`) |
| Database | SQLite (PostgreSQL-compatible, [ADR-004](docs/adr/ADR-004-database-layer.md)) |
| Testing | `pytest`, `pytest-asyncio`, `respx`; `vitest`, `jsdom`, Testing Library, `axe-core` |
| Delivery | Dockerfiles, Docker Compose ([deploy/](deploy/context.md)), GitHub Actions CI & GHCR images |

---

## Quick Start

Full guide: **[SETUP.md](SETUP.md)** and **[docs/deployment.md](docs/deployment.md)**.

```bash
git clone https://github.com/Santhosh-p653/oryva.git
cd oryva
cp .env.example .env    # Add your Sarvam credentials locally. Never commit .env.
```

Then start the backend (port `8000`) and frontend (port `3000`) following [SETUP.md](SETUP.md), sign in, and visit:
- **`/dashboard`** — next step, recent readings, baselines
- **`/read`** — paragraph & RSVP reading engine
- **`/calibrate`** — 3-passage baseline calibration per language
- **`/tools/scan`** — Document AI parse, Transliterate, and live Sarvam Voice Agent

A 20-second silent demo of the early reading/onboarding screens: [docs/demo/oryva-demo.webm](docs/demo/oryva-demo.webm).

---

## Environment Variables

Template: **[.env.example](.env.example)**. Keep all secrets strictly in your local `.env` or runtime hosting environment—**never** in GitHub Actions secrets or browser code.

| Variable | Where used | Purpose |
|---|---|---|
| `SARVAM_API_KEY` | Backend (`config.py`) | Sarvam API key (optional; core app works without it) |
| `SARVAM_ORG_ID`, `SARVAM_WORKSPACE_ID`, `SARVAM_APP_ID` | Backend (`config.py`) | Non-secret Samvaad Voice Agent identifiers for the signed-URL proxy |
| `ORYVA_DATABASE_URL` | Backend | Database URL (defaults to `backend/oryva.db`) |
| `ORYVA_ALLOWED_ORIGINS` | Backend | Allowed CORS/CSRF origins (default `http://localhost:3000`) |
| `ORYVA_COOKIE_SECURE`, `ORYVA_SESSION_DAYS` | Backend | Session cookie settings |
| `ORYVA_AI_DAILY_BUDGET_INR` | Backend | Per-user daily AI budget in ₹ (default `5`) |
| `ORYVA_AUDIO_CACHE_DIR` | Backend | TTS WAV cache directory (git-ignored) |
| `ORYVA_BACKEND_URL` | Frontend proxy | Backend origin for Next.js `/api` rewrites (default `http://localhost:8000`) |
| `NEXT_PUBLIC_SITE_URL` | Frontend build | Public URL for SEO metadata, Open Graph, and sitemap (optional `ORYVA_SITE_URL` repo variable in CI) |

---

## Testing & CI

```bash
cd backend && python -m pytest -q        # offline backend tests
cd frontend && npm test                  # vitest --run
cd frontend && npm run typecheck         # tsc --noEmit
python eval/run_eval.py                  # offline question-quality checks
```

GitHub Actions automates:
- **Fast CI** (`.github/workflows/fast-ci.yml`): runs only affected backend `pytest` files and frontend `vitest --changed` tests on PRs/branch pushes.
- **Full CI** (`.github/workflows/full-ci.yml` → `ci.yml`): runs the complete offline test suites, migrations, typecheck, and build.
- **Release Video** (`.github/workflows/release-video.yml`): manual dispatch (`workflow_dispatch`) to record ~80s EN+TA narrated 1080p MP4s.
- **Capture Screenshots** (`.github/workflows/screenshots.yml`): captures all 10 module screenshots into [`docs/screenshots/`](docs/screenshots/README.md).
- **Live Hosting (AWS Lightsail, Mumbai):** running via Docker Compose + Caddy HTTPS at **[https://oryva.duckdns.org](https://oryva.duckdns.org)** (`lightsail-deploy.yml` removed in `v6` so tag pushes do not interfere with the live instance).

See **[docs/deployment.md](docs/deployment.md)** and **[docs/release-video.md](docs/release-video.md)** for full setup details.

---

## Known Limitations

- Document AI uploads on `/tools/scan` are **stateless** (not saved to a personal reading library or quiz table yet).
- No RAG / vector database is built yet; Document AI text is passed directly to the Voice Agent via `agent_variables.passage_context`.
- The 27 passages in the 9 newer Indian languages have not yet had native-speaker review ([content/curated/context.md](content/curated/context.md)).
- Only `sarvam-105b` chat and Bulbul TTS (`bulbul:v4-flash`) have confirmed live runs; Samvaad Voice Agent returns upstream `401` in production (deferred); other Sarvam services await live verification.
- Phase 6 (guided pace) is planned, not built. Saving readings, quizzes, baselines, and OLS/EMA analytics (`/read`, `/calibrate`, `/tools/scan`, `/dashboard`) requires signing in; `/`, `/library`, `/news`, and `/privacy` work without login.
- Rate limits are in memory and per process (run one backend replica).

---

## Documentation

| Document | Contents |
|---|---|
| [Case Study](docs/case-study.md) | Round 1 (family) & Round 2 (live testers, `v6` → `v7`) feedback loop |
| [Problem](docs/problem.md) | Why existing speed-reading tools fail readers |
| [Idea](docs/idea.md) | Vision, core loop, principles, and Sarvam AI model |
| [Architecture](docs/architecture.md) | System diagrams, Samvaad signed-URL flow, metric definitions, security rules |
| [High-Level Design](docs/high-level-design.md) | Components, request lifecycle, and data flows |
| [Low-Level Design](docs/low-level-design.md) | Client interfaces, API contracts, and settled edge cases |
| [Schema](docs/schema.md) | Database tables (implemented and planned) |
| [Implementation Plan](docs/implementation-plan.md) | Phase checklists and open items |
| [Deployment](docs/deployment.md) | Live Lightsail HTTPS (`https://oryva.duckdns.org`), DuckDNS + Caddy, CI, GHCR images |
| [SEO](docs/seo.md) | Public routes, `noindex` rules, `robots.txt`, `sitemap.xml`, JSON-LD, and live URL verification |
| [ADRs](docs/adr/context.md) | Architecture Decision Records (`001`–`008`) |
| [Setup](SETUP.md) · [Agent Rules](AGENTS.md) | Local install commands and coding-agent guidelines |

---

## Author & License

Licensed under the **[Apache License 2.0](LICENSE)**.

Built by **Santhosh P** — [GitHub](https://github.com/Santhosh-p653) · `santhosh11042007@gmail.com`

<!--
SEO keywords: Oryva, open source reading speed trainer, reading comprehension app, Effective WPM,
speed reading with comprehension, Tamil speed reading, Indian language reading trainer, Hindi reading app,
Sarvam AI, Sarvam Voice Agents, Samvaad SDK, Sarvam Document AI, Sarvam Transliterate, Bulbul TTS,
Saaras STT, Dictate, Mayura Translate, Tanglish voice assistant, RSVP reader, WCAG AA accessible reader,
Next.js FastAPI SQLite open source education app
-->
