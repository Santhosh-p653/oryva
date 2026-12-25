# backend/app
Purpose: Application code.
Contents:
- `config.py`: key loading (`SecretStr`, `Settings`, `AINotConfiguredError`, log redaction) and `AppConfig`.
- `main.py`: `create_app()`; routes `/health`, `/api/auth/*`, `/api/settings`; CORS and Origin check.
- `db.py`: engine and session factory.
- `models.py`: `User`, `UserSettings`, `AuthSession`.
- `repository.py`: data access.
- `schemas.py`: Pydantic request and response models.
- `security.py`: argon2 hashing, session tokens, `RateLimiter`.
Planned, not implemented: `ai/sarvam/` (Phase 0), `modules/` (Phases 2 to 7).
Depends on: packages in `AGENTS.md` rule 5.
Used by: `backend/tests`, `scripts/check_env.py`, `migrations/`.
Rules: No secrets in responses or logs.
Status: In progress (Phase 1).
Last updated: 2026-12-25, Phase 1.
