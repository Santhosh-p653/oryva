<div align="center">

# Oryva

### Read Faster. Understand Deeper. Remember Longer.

**An open-source reading speed and comprehension trainer for English and 10 Indian languages—with Effective WPM, personal baselines, Document AI, transliteration, and real-time voice powered by [Sarvam AI](https://www.sarvam.ai/).**

<p>
  <a href="LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/License-Apache%202.0-4F46E5?style=for-the-badge"></a>
  <img alt="Release: v3.0" src="https://img.shields.io/badge/Release-v3.0-0F766E?style=for-the-badge">
  <img alt="Languages: 11" src="https://img.shields.io/badge/Languages-English%20%2B%2010%20Indic-4F46E5?style=for-the-badge">
  <img alt="Sarvam AI: 10 Services" src="https://img.shields.io/badge/Sarvam%20AI-10%20Services-0F766E?style=for-the-badge">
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
  <a href="https://github.com/Santhosh-p653/oryva/releases/tag/v3.0">Release v3.0</a> ·
  <a href="#index">Index</a> ·
  <a href="#quick-start">Quick Start</a> ·
  <a href="docs/case-study.md">Case Study</a> ·
  <a href="docs/architecture.md">Architecture</a>
</p>

</div>

---

Oryva helps readers train **reading speed without sacrificing comprehension**. Instead of celebrating raw words per minute from skimming, Oryva computes **Effective WPM** (`WPM × quiz accuracy`) and compares your sessions against your own **calibrated baseline per language**.

With **`v3.0`**, Oryva adds **stateless Document AI parsing**, **Indic script transliteration**, and the official **Sarvam Voice Agents (Samvaad)** real-time assistant (Tamil-first, Tanglish, and English)—all keeping `SARVAM_API_KEY` strictly on the server.

## Index

- [Why Oryva](#why-oryva)
- [Case Study: 3 Family Feedbacks](#case-study-3-family-feedbacks)
- [Features & Status](#features--status)
- [Sarvam AI Integrations (10 Services)](#sarvam-ai-integrations-10-services)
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
| 11 languages (English, Hindi, Bengali, Tamil, Telugu, Kannada, Malayalam, Marathi, Gujarati, Punjabi, Odia); 33 curated passages, 132 questions | Built, no AI |
| Paragraph mode (WPM estimate) & RSVP mode (WPM measured), pause-aware timer, focus mode, keyboard shortcuts | Built, no AI |
| Comprehension quiz, Effective WPM, 3-passage baseline calibration per language | Built, no AI |
| Public SEO pages (`/`, `/library`, `/privacy`), metadata, Open Graph, `robots.ts`, `sitemap.ts`, JSON-LD | Built, no AI |
| Advance page loading (middleware redirect, skeletons, `next/dynamic`, `next/font`) | Built, no AI |
| Active learning: reverse outline, analogy, recall with grounded `sarvam-105b` feedback (no numeric score) | Tested against mocks |
| Spoken answers (Dictate `/v2/dictate`) | Tested against mocks |
| Listen to passages or feedback (Bulbul `bulbul:v4-flash`) | Tested against mocks |
| Sentence & feedback translation (Mayura `mayura:v1`; marks reading `assisted`) | Tested against mocks |
| Oral reading of whole passages (Saaras v4 batch `saaras:v4`, word-level alignment & Oral WPM) | Tested against mocks |
| AI-drafted quiz questions checked by evidence + Prism (`UNREVIEWED`) | Tested against mocks |
| **Document AI Parse** (`/tools/scan`, PDF/PNG/JPEG/TIFF, max 5 MB, stateless) | Tested against mocks |
| **Transliterate** (`/tools/scan`, up to 1,000 chars across 11 languages) | Tested against mocks |
| **Sarvam Voice Agent (Samvaad)** (`/tools/scan`, official browser SDK + server-side signed-URL proxy) | Tested against mocks |
| Per-user `ai_usage` table & daily AI rupee budget (`ORYVA_AI_DAILY_BUDGET_INR`, default ₹5) | Tested against mocks |
| Guided pace (Phase 6) & Analytics / Personalization (Phase 7) | Planned |

---

## Sarvam AI Integrations (10 Services)

Only [backend/app/config.py](backend/app/config.py) reads `SARVAM_API_KEY`, and only [backend/app/ai/sarvam/](backend/app/ai/sarvam/context.md) calls Sarvam.

| # | Product / Model | Endpoint | Where used |
|---|---|---|---|
| 1 | **Token Factory Chat** (`sarvam-105b`) | `POST /v2/chat/completions` | Active-learning feedback, key ideas, question drafting |
| 2 | **Open-weight Chat** (`glm5.3-flash`, `deepseekv4.1-flash-1214`) | `POST /v2/chat/completions` | Optional secondary question drafting (gated by eval) |
| 3 | **Sarvam Prism** (`sarvam-prism`) | `POST /v2/systemone` | Answer screening & drafted-question answerability (`P(yes) >= 0.9`) |
| 4 | **Dictate** | `POST /v2/dictate` | Short spoken answers in active learning |
| 5 | **Saaras v4 Batch STT** (`saaras:v4`, verbatim) | Batch job API | Oral reading transcripts & Oral WPM alignment |
| 6 | **Bulbul TTS** (`bulbul:v4-flash`) | `POST /text-to-speech` | Read-aloud passages & feedback with chunk caching |
| 7 | **Mayura Translate** (`mayura:v1`) | `POST /translate` | Sentence/feedback translation (marks reading `assisted`) |
| 8 | **Transliterate** | `POST /transliterate` | Script conversion on `/tools/scan` (≤1,000 chars) |
| 9 | **Document AI Parse** | `POST /doc-ai/v1/job/parse` | PDF/image text extraction on `/tools/scan` (≤5 MB) |
| 10 | **Voice Agents (Samvaad)** (`@sarvam/voice-agents-sdk`) | Signed-URL proxy `/api/sarvam/` | Real-time Tamil/Tanglish/English voice assistant on `/tools/scan` |

*(The owner reported live runs of `verify_sarvam.py` and `verify_sarvam_languages.py` on `sarvam-105b` on 2026-12-26; the other services still await live owner verification.)*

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

GitHub Actions runs offline tests on every push and builds/pushes GHCR images from `master` and `v*` tags (`.github/workflows/ci.yml`, `.github/workflows/docker.yml`). Note that `v3.0` removes the unintended `node@26` peer shim pulled by `@sarvam/voice-agents-sdk@0.0.42` in CI and `frontend/Dockerfile`.

---

## Known Limitations

- Document AI uploads on `/tools/scan` are **stateless** (not saved to a personal reading library or quiz table yet).
- No RAG / vector database is built yet; Document AI text is passed directly to the Voice Agent via `agent_variables.passage_context`.
- The 27 passages in the 9 newer Indian languages have not yet had native-speaker review ([content/curated/context.md](content/curated/context.md)).
- Only `sarvam-105b` chat has owner-reported live runs; other Sarvam services await live verification.
- Phases 6 (guided pace) and 7 (analytics & personalization) are planned, not built.
- Rate limits are in memory and per process (run one backend replica).

---

## Documentation

| Document | Contents |
|---|---|
| [Case Study](docs/case-study.md) | Grandma, mom, and girlfriend feedback loop + what was added after |
| [Problem](docs/problem.md) | Why existing speed-reading tools fail readers |
| [Idea](docs/idea.md) | Vision, core loop, principles, and Sarvam AI model |
| [Architecture](docs/architecture.md) | System diagrams, Samvaad signed-URL flow, metric definitions, security rules |
| [High-Level Design](docs/high-level-design.md) | Components, request lifecycle, and data flows |
| [Low-Level Design](docs/low-level-design.md) | Client interfaces, API contracts, and settled edge cases |
| [Schema](docs/schema.md) | Database tables (implemented and planned) |
| [Implementation Plan](docs/implementation-plan.md) | Phase checklists and open items |
| [Deployment](docs/deployment.md) | CI, GHCR Docker images, and Compose guide |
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
