# Tasks: Phase 5, Active Learning

Status: APPROVED (owner, 2026-12-26: D1 to D6). In progress. Each task ends with its tests run and the result reported.

- [x] T0 Dictate clip fields and SDK call shape confirmed in `sarvamai` 0.1.52 (`client.dictate.transcribe`). Recorded in ADR-007.
- [x] T1 `languages/dictate.py` (23 codes) and `ai/sarvam/dictate_client.py`, shared `call_with_retry` in `client.py`. 19 Dictate tests pass; existing client tests unchanged and passing.
- [x] **Checkpoint A**
- [x] T2 Migration `0005_active_learning` (after the owner's `0004`), models `PassageKeyIdea`, `ActivityAttempt`. Migration tests pass.
- [x] T3 Evaluation schemas, prompts, parser, grounding and level caps in `ai/sarvam/evaluation.py`; API schemas in `active_learning/schemas.py`. 30 unit tests pass.
- [x] T4 Key-ideas draft generation, stored once as `UNREVIEWED`.
- [x] **Checkpoint B**
- [x] T5 `active_learning/router.py` and `service.py`, wired in `create_app`. 35 integration tests pass.
- [x] T6 Frontend hub, three activities, `VoiceInput`, `EvaluationView`, link from the quiz result. 22 tests pass, `tsc` clean, `next build` passes.
- [ ] **Checkpoint C:** full frontend suite re-run after the owner's 11-language test fix (`6f7a0d4`). Backend full suite: 308 passed.
- [ ] T7 Golden set and pipeline test.
- [ ] T8 `scripts/verify_sarvam_dictate.py` (needs the AGENTS.md rule 6 exception). Mock-tested, never run by the agent.
- [ ] T9 Review pass for regressions and security.
- [ ] T10 Docs. Done: ADR-007, plan, schema, architecture module map and flow, high-level design, design guide. Open: `context.md` files for the new code folders and files, README.
