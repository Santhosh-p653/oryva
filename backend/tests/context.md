# backend/tests
Purpose: Offline pytest suite.
Contents:
- `conftest.py`: in-memory app, clients with an allowed Origin, fake settings with no key.
- `test_config.py`: key loading, precedence, placeholder handling, masking, log redaction.
- `test_api.py`: health, auth flows and errors, CSRF, rate limits, settings validation, user isolation.
- `test_db.py`: migration up and down, round trip, unique email.
Depends on: `app/`.
Used by: developers and CI.
Rules: No network calls. Fake keys only (`test-key-do-not-use`).
Status: Written, not yet run (Phase 1).
Last updated: 2026-12-25, Phase 1.
