# Implementation Plan: Phase 1

> Draft. The earlier "plan v2" is not in the repo, so this plan is written from the existing docs and is not a copy of it. Review and adjust before building.

## Goal

Ship the smallest working loop: calibrate, read a curated passage, answer questions, and see WPM, accuracy and Effective WPM against a baseline. English first, Tamil next, with curated content only. No AI calls in Phase 1.

## Scope

In scope:
- Reading engine, comprehension engine (curated questions), analytics
- Local storage of attempts and baselines
- Minimal frontend with the four screens in `ui-style-guide.md`
- Config loader and tests from the Phase 0 spec

Out of scope:
- AI-generated questions (needs `ai/sarvam`)
- Cognitive training, personalization
- Accounts, sync, payments

## Prerequisites (Phase 0 done)

- [ ] `.gitignore`, `.env.example`, `backend/app/config.py` and its tests
- [ ] `scripts/check_env.py` working
- [ ] `context.md` in every folder
- [ ] ADR-002 written (English and Tamil word counting)

## Milestones

### M1: Decisions and content (before code)
- Write ADR-002: how words are counted in English and Tamil.
- Fix the exact formulas in `architecture.md` (Effective WPM, baseline).
- Choose the stack: backend framework, frontend framework, storage (a decision record for each).
- Curate at least 10 English passages with 5 questions each; license and source recorded.
- Done when: ADRs approved and content files reviewed.

### M2: Data layer
- Implement the tables needed for Phase 1 from `schema.md` (create that file first).
- Store passages, attempts, quiz attempts (with `kind`), and per-language baselines.
- Done when: create and read round trips pass in tests.

### M3: Metrics core
- Implement `words_per_minute`, `mcq_accuracy`, `effective_wpm`, `calibrate_baseline` per `low-level-design.md`.
- Settle edge cases: zero time, zero answers, minimum attempts for a baseline.
- Done when: unit tests cover normal and edge cases with fixed examples.

### M4: Backend API
- Endpoints: list passages, start and finish reading, submit answers, get results, get baseline.
- Input validation at every boundary; no secrets in responses or logs.
- Done when: API tests pass with no network calls.

### M5: Frontend
- Build calibration, reading, quiz and results screens using the design tokens.
- Meet the accessibility checklist.
- Done when: a user completes the full loop in a browser.

### M6: Tamil support
- Add Tamil passages and questions; apply ADR-002 counting.
- Separate baselines per language.
- Done when: the loop works in Tamil with reviewed content.

### M7: Hardening and release
- Review the repo for secrets; confirm `.env` is untracked.
- Update `README.md`, `SETUP.md` and every `context.md`.
- Tag `v0.1.0`.

## Risks

| Risk | Mitigation |
|---|---|
| Tamil word counting is ambiguous | ADR-002 before M6; test with real samples |
| Short passages give noisy accuracy | Minimum passage length and question count |
| Content licensing | Record source and license for each passage |
| Scope creep into AI features | Phase 1 has no AI calls; log ideas in the next phase |

## Open questions for you

1. Which backend and frontend stack do you want?
2. Web only, or also mobile?
3. Is local-only storage acceptable for Phase 1?
4. Who writes or sources the curated passages?
