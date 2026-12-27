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
- `test_dictate.py`: Dictate client and the language map (respx mocks).
- `test_evaluation.py`: grounded evaluation and key-idea drafting (respx mocks).
- `test_active_learning_api.py`: Phase 5 API: options, transcription, outline, analogy, recall, retry, revisions, isolation, limits.
- `test_active_learning_db.py`: migration `0005` and the Phase 5 tables.
- `test_ai_products.py`: Sarvam products, offline: language codes, limiters, prices, usage table and budget, Prism, the checked question pipeline, Bulbul, Mayura, Saaras batch, oral-reading alignment and their API routes.
- `test_doc_transliterate.py`: stateless Document AI parse and Transliterate clients and `/api/tools/*` routes, against fakes.
- `test_dubbing.py`: Sarvam Content Studio / Dubbing client (12 languages, Odia `or-IN`) and `scripts/dub_demo_video.py` (dry run, decline, cap, EN/TA videos + all 12 SRTs), against fakes.
- `test_narrate_release.py`: `scripts/narrate_release_video.py` (Bulbul TTS English + Tamil narration, SRT generation, ffmpeg muxing), against fakes.
- `test_samvaad.py`: Samvaad signed-URL proxy client and `/api/sarvam/*` routes (auth, allowlist, key isolation), against `httpx.MockTransport`.
- `test_verify_products.py`: `scripts/verify_sarvam.py` product flags, `scripts/verify_sarvam_dictate.py` and `eval/run_eval.py --model`, against fakes only.
Depends on: `app/`, `content/curated/passages.json`, `content/curated/questions.json`.
Used by: developers and CI.
Rules: No network calls. Fake keys only (`test-key-do-not-use`). Time comes from `app.state.clock`, replaced in tests.
Status: 2026-12-26 full suite: 351 passed, 1 failed (`test_reading.py::test_content_file_is_valid`, since fixed; that file then passed alone, 21 tests). 2026-12-27: `test_ai_products.py` and `test_verify_products.py` 29 passed, 1 failed (`test_open_weight_lists_models_and_writes_a_run_file_for_run_eval`: recorded tokens 600, test expects 500; not yet investigated). 2026-12-27 (`feat/transliterate`): `test_doc_transliterate.py` + `test_ai_products.py` had 23 passed and 8 `tmp_path` setup errors (`WinError 5` on system temp dir). The full suite has not been re-run since.
Last updated: 2026-12-27.
