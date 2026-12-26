# backend/tests
Purpose: Offline pytest suite.
Contents:
- `conftest.py`: in-memory app, clients with an allowed Origin, fake settings with no key.
- `test_config.py`: key loading, precedence, placeholder handling, masking, log redaction.
- `test_api.py`: health, auth flows and errors, CSRF, rate limits, settings validation, user isolation.
- `test_db.py`: migration up and down, round trip, unique email.
- `test_sarvam_client.py`: Sarvam client against `respx` mocks: request format, retry, errors, validation, usage, limiter.
- `test_verify_sarvam.py`: `scripts/verify_sarvam.py` against mocks: budget, key missing, declined prompt.
- `test_reading.py`: ADR-002 word counting (English, Tamil, NFC, zero-width), WPM, curated content checks, passage and reading-session API (paragraph, RSVP, time checks, conflicts, CSRF, user isolation, history).
- `test_quiz.py`: ADR-005 rules (scoring, Effective WPM, baseline median and selection), questions file checks, quiz API (hidden answers, finished-only, once only, invalid answers, per user, CSRF), calibration (paragraph only, 3 passages, per language, per user), comparison with the baseline.
- `multilingual_fixtures.py`: synthetic passage and question per target language (not native-reviewed).
- `test_multilingual.py`: registry (all 11 verified by default; refusal paths use a test registry with languages set back to unverified), structured errors, validators, generator for all 11 languages (mocked), per-language stats, database language metadata, and `scripts/verify_sarvam_languages.py` against mocks.
- `test_languages.py`: all 11 languages: backend language list matches the registry, Odia chat vs Dictate codes, word and grapheme counts per script, curated content per language, letter-count rule, settings accept every language and reject others, passages and calibration for new languages, baselines isolated per language.
- `test_eval.py`: `eval/run_eval.py` against the curated gold set and temporary candidate files.
Depends on: `app/`, `content/curated/passages.json`, `content/curated/questions.json`.
Used by: developers and CI.
Rules: No network calls. Fake keys only (`test-key-do-not-use`). Time comes from `app.state.clock`, replaced in tests.
Status: Full suite on 2026-12-25: 122 passed. The earlier log-test failure came from Alembic disabling existing loggers; fixed in `migrations/env.py`.
Last updated: 2026-12-25, Phase 2.
