# backend/app
Purpose: Application code.
Contents:
- `config.py`: key loading (`SecretStr`, `Settings`, `AINotConfiguredError`, log redaction) and `AppConfig` (database, origins, cookies, daily AI budget `ORYVA_AI_DAILY_BUDGET_INR`, audio cache dir `ORYVA_AUDIO_CACHE_DIR`).
- `main.py`: `create_app()`; routes `/health`, `/api/auth/*` (including `DELETE /api/auth/me`), `/api/settings`, `/api/passages` (and `/questions`), `/api/reading-sessions` (and `/finish`, `/quiz`), `/api/baselines`, `/api/calibration/{language}`, `/api/news/daily`, `/api/analytics/insights`; CORS and Origin check. Syncs curated passages and questions on startup. Sets up the `ai_usage` recorder and registers the active-learning and AI-feature routes.
- `analytics_ml.py`: lightweight stdlib ML/statistical reading analytics (EMA smoothing, OLS regression trend & next-session WPM prediction, outlier detection, pace recommendations).
- `daily_news.py`: Daily Newspaper RSS reader (today/yesterday only, 48h window, vocabulary extraction, 15-min TTL cache, The Hindu & BBC News public RSS feeds).
- `ai_features.py`: ADR-008 routes: listening sessions and cached audio (Bulbul), sentence and feedback translation (Mayura, marks readings assisted), oral reading (Saaras batch, background job), AI-drafted questions (sarvam-105b plus open-weight models, Prism), stateless Document AI parse (`/api/tools/doc-parse`), Transliterate (`/api/tools/transliterate`), Samvaad signed-URL proxy (`/api/sarvam/config`, `/api/sarvam/orgs/{org_id}/workspaces/{workspace_id}/apps/{app_id}/url`), `/api/ai/usage`.
- `ai_usage.py`: `UsageRecorder` (writes `ai_usage`), `bind_user`, `require_budget`, `spent_today`, `usage_summary`.
- `oral_reading.py`: word-level alignment of a transcript to its passage; oral WPM. Pure code.
- `db.py`: engine and session factory.
- `models.py`: `User`, `UserSettings`, `AuthSession`, `Passage`, `ReadingSession` (with `assisted`), `Question` (with `model`, `prompt_version`), `QuizAttempt`, `Baseline`, `PassageKeyIdea`, `ActivityAttempt`, `AIUsage`, `ListeningSession`, `OralReading`, `TranslationCache`.
- `text_metrics.py`: ADR-002 word count, Tamil letter count, grapheme count for other Indic scripts (`regex`), WPM.
- `quiz.py`: ADR-005 scoring, Effective WPM, baseline (pure functions).
- `content.py`: loads and validates `content/curated/passages.json` and `questions.json` (all 11 languages).
- `repository.py`: data access. Quizzes and calibration use curated questions only; assisted readings never feed baselines.
- `schemas.py`: Pydantic request and response models.
- `security.py`: argon2 hashing, session tokens, `RateLimiter`.
- `active_learning/`: Phase 5 routes and logic. See its `context.md`.
- `languages/`: language registry, per-API language codes and output validation. See its `context.md`.
- `ai/`: AI integrations. See its `context.md`.
Planned, not implemented: `modules/` (Phases 6 to 7).
Depends on: packages in `AGENTS.md` rule 5, plus `sarvamai` and `regex` (approved by the user).
Used by: `backend/tests`, `scripts/`, `eval/run_eval.py`, `migrations/`.
Rules: No secrets in responses or logs. AI output never becomes a headline metric.
Status: Phases 1 to 5 built; ADR-008 products built and tested against mocks.
Last updated: 2026-12-27.
