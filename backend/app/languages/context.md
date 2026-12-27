# backend/app/languages
Purpose: Language registry, per-API Sarvam language codes and output validation. Decisions and audit: [ADR-006](../../../docs/adr/ADR-006-multilingual-generation.md); per-API codes: [ADR-008](../../../docs/adr/ADR-008-sarvam-products.md).
Contents:
- `__init__.py`: public names. Import from the package.
- `registry.py`: `LanguageSpec`, `ValidationConfig`, `SarvamSupport`, `LanguageRegistry`, `REGISTRY` (11 languages), `LanguageError` (structured error with `to_dict()`).
- `validation.py`: `GeneratedQuestion`, `Issue`, `QualityReport`, named validators (`structure`, `script`, `function_words`), `register_validator`, `evaluate_question`, `script_ratio`, `passage_matches_language`.
- `dictate.py`: the 23 Dictate language codes (Odia `or-IN`) and `dictate_code`.
- `codes.py`: `API_CODES` and `api_code(api, language)` for TTS, translation, batch STT and Dictate. Odia is `od-IN` everywhere except Dictate. Chat and Prism take no code.
Depends on: `backend/app/text_metrics.py`.
Used by: `backend/app/ai/sarvam/`, `backend/app/ai_features.py`, `scripts/verify_sarvam_languages.py`, `backend/tests`.
Rules: No network calls and no Sarvam calls here. Set a language to `verified` only after `scripts/verify_sarvam_languages.py` passes for it.
Status: Implemented. All 11 languages verified for sarvam-105b chat (owner probe, 2026-12-26). Other APIs' codes are from the docs, not a live check.
Last updated: 2026-12-27.
