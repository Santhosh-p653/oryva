# docs/adr
Purpose: Architecture decision records.
Contents:
- `ADR-003-sessions-and-csrf.md`: cookie sessions, Origin check, password and rate-limit rules.
- `ADR-004-database-layer.md`: SQLite via SQLAlchemy and Alembic, PostgreSQL-compatible.
- `ADR-001-sarvam-integration.md`: SDK, timeouts, retry, limits, validation, usage records (Proposed).
- `ADR-002-word-counting-and-wpm.md`: Word counting for English, Tamil and (addendum) nine more Indic languages, active time, paragraph vs RSVP WPM (Accepted).
- `ADR-007-active-learning-evaluation.md`: Phase 5 activities, key-idea drafting, grounded evaluation with `sarvam-105b`, Dictate voice input (Proposed).
- `ADR-006-multilingual-generation.md`: Sarvam chat language audit, language registry, verification gate, output-language rules, per-language stats (Proposed).
- `ADR-005-effective-wpm-and-baseline.md`: quiz scoring, Effective WPM = WPM × accuracy, 3-passage calibration per language, comparison rules (Accepted; formula to be confirmed by the owner).
- `ADR-007-active-learning-evaluation.md` also has a 2026-12-27 amendment: reasoning off for evaluation and key ideas (needs the owner's confirmation).
- `ADR-008-sarvam-products.md`: Bulbul, Mayura, Saaras batch, Prism and open-weight question drafting; language codes, checked-draft pipeline, metric isolation, prices, limits, usage table and daily budget (Proposed; an as-built record, decisions to be confirmed by the owner).
Depends on: nothing.
Used by: all code and docs.
Rules: One decision per file. Supersede, do not rewrite, accepted ADRs.
Status: 001 to 008 written.
Last updated: 2026-12-27.
