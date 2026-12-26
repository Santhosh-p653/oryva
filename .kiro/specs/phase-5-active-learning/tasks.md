# Tasks: Phase 5, Active Learning

Status: DRAFT. Nothing starts until the owner answers D1 to D6 in design.md and approves this spec.
Each task ends with its tests run and the result reported. Stop and report at every checkpoint.

- [ ] T0 Confirm the open API details against the Sarvam reference: Dictate clip fields (`style.preset`, `mode`, `language_code`, response fields) and SDK call shape in 0.1.52. Record in ADR-007.
- [ ] T1 `languages/dictate.py` (en, ta map) and `ai/sarvam/dictate_client.py`, with the shared retry helper (or a copy, per F7). Mock tests. Run the existing 25 client tests.
- [ ] **Checkpoint A:** existing suite green, Dictate client tested.
- [ ] T2 Migration `0004_active_learning`, models `PassageKeyIdea` and `ActivityAttempt`. Migration up and down test, models-match-migration test.
- [ ] T3 Evaluation schemas, prompts, parser and grounding filter in `ai/sarvam/evaluation.py` and `active_learning/schemas.py`. Unit tests, including injection and fabricated-quote cases.
- [ ] T4 Key-ideas draft generation (per D1), stored once as `UNREVIEWED`.
- [ ] **Checkpoint B:** evaluation pipeline works against mocks for outline, analogy and recall.
- [ ] T5 `active_learning/router.py`, `include_router` in `create_app`, the five endpoints. Integration tests.
- [ ] T6 Frontend: hub, three activities, `VoiceInput`, result view. Vitest and axe tests.
- [ ] **Checkpoint C:** full backend and frontend suites, `tsc --noEmit`, `next build`.
- [ ] T7 Golden set and pipeline test (T9 in design.md).
- [ ] T8 `scripts/verify_sarvam_dictate.py` (only if D4 is approved). Mock-tested, never run by the agent.
- [ ] T9 Review pass for regressions and security: diff against R7 file list, log check for prompts and transcripts, per-user access, rate limits.
- [ ] T10 Docs: ADR-007, plan, schema, architecture, README, `context.md` files. Report what was verified and what was not.
