# Implementation Plan

> Replaces the earlier draft. Stack and phases follow the user's approved plan: **Next.js** (React, TypeScript) frontend, **FastAPI** backend, **SQLite** via SQLAlchemy (kept PostgreSQL-compatible), and **Sarvam AI** for AI features.

## Phase status

| Phase | Scope | Status |
|---|---|---|
| 0 | Foundation: key config, `/health`, `check_env.py`, Sarvam integration layer, `verify_sarvam.py`, eval skeleton, schema and ADRs | Partly done (see below) |
| 1 | Auth, onboarding and typography settings. No AI calls. Voice-ready UI | Code written, tests not yet run |
| 2 | Reading engine (paragraph and RSVP modes, timing, WPM) | Not started |
| 3 | Curated content and multi-passage baseline calibration | Not started |
| 4 | Sarvam question generation | Not started |
| 5 | Reverse outlining and analogy | Not started |
| 6 | Guided pace and controlled comparisons | Not started |
| 7 | Analytics and personalization | Not started |
| 8 | Hardening and deployment | Not started |

Post-MVP: delayed recall, Magnetic Memory, Zeigarnik features. Voice commands and text-to-speech (Sarvam STT/TTS) come after the Sarvam layer is verified.

## Phase 0 checklist

- [x] `.gitignore`, `.env.example`
- [x] `backend/app/config.py` (masked key, env wins over file, log redaction, `AINotConfiguredError`)
- [x] `scripts/check_env.py`
- [x] `GET /health` returning `ai_configured` only
- [ ] Sarvam client in `backend/app/ai/sarvam/` (timeouts, retry with backoff, rate limiter, response validation, usage and cost records)
- [ ] `scripts/verify_sarvam.py` (user runs it; budget cap)
- [ ] `eval/dataset/v1/` and `eval/run_eval.py`
- [x] `docs/schema.md` (Phase 1 tables; later tables listed as planned)
- [ ] ADR-001 Sarvam integration, ADR-002 word counting and WPM

## Phase 1 checklist

- [x] SQLite through SQLAlchemy 2 and Alembic: `users`, `user_settings`, `auth_sessions`
- [x] Auth API: register, login, logout, current user. argon2 hashes, HttpOnly SameSite=Lax cookie, `Origin` check, generic login errors, in-memory rate limits
- [x] Settings API with server-side validation and defaults; reset covers display settings only; target WPM never changes on its own
- [x] Next.js screens: welcome, register, login, onboarding (3 steps with live preview), dashboard, settings
- [x] Voice-ready markup: labels, `lang` on passages, focus on step headings, live regions
- [x] ADR-003 sessions and CSRF, ADR-004 database layer
- [ ] **Run and fix backend tests** (`backend/tests/`)
- [ ] **Run and fix frontend tests** (`frontend/src/**/*.test.*`)
- [ ] Manual check at 360px width and with a screen reader
- [ ] Tag `v1.0` after the tests pass

## Known technical debt

- Rate limiting is in memory and per process.
- Tamil uses system fonts only (Noto Sans Tamil, Nirmala UI, Latha). Devices without them fall back to the default font.
- The client-side route guard is for usability; the server checks the session on every API call.
