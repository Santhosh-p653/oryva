# backend/app/languages
Purpose: Language registry and output validation for multilingual question generation. Decisions and audit: [ADR-006](../../../docs/adr/ADR-006-multilingual-generation.md).
Contents:
- `__init__.py`: public names. Import from the package.
- `registry.py`: `LanguageSpec`, `ValidationConfig`, `SarvamSupport`, `LanguageRegistry`, `REGISTRY` (11 languages), `LanguageError` (structured error with `to_dict()`).
- `validation.py`: `GeneratedQuestion`, `Issue`, `QualityReport`, named validators (`structure`, `script`, `function_words`), `register_validator`, `evaluate_question`, `script_ratio`, `passage_matches_language`.
Depends on: `backend/app/text_metrics.py`.
Used by: `backend/app/ai/sarvam/question_generation.py`, `scripts/verify_sarvam_languages.py`, `backend/tests/test_multilingual.py`.
Rules: No network calls and no Sarvam calls here. Set a language to `verified` only after `scripts/verify_sarvam_languages.py` passes for it.
Status: Implemented. English and Tamil verified; nine languages unverified.
Last updated: 2026-12-26.
