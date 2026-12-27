"""Sarvam `language_code` for each API family, keyed by the short codes stored in `passages.language`.

Odia is `od-IN` on every API used here except Dictate, which takes `or-IN`
(https://docs.sarvam.ai/api/developer-tools/build-with-ai.md, "Instructions for AI agents"; checked 2026-12-27).
Chat and Prism take no language code: the language is set in the prompt.

Sources (checked 2026-12-27):
- Text to speech, Bulbul v4 Flash: 11 codes (https://docs.sarvam.ai/api/api-guides-tutorials/models/bulbul.md).
- Translation, Mayura: the same 11 codes (https://docs.sarvam.ai/api/api-guides-tutorials/models/mayura.md).
- Batch speech to text, Saaras v4: 23 codes, of which Oryva uses its 11
  (https://docs.sarvam.ai/api/getting-started/models.md, "23-language set").
- Dictate: `app/languages/dictate.py`.
This is documentation, not a live check.
"""

from __future__ import annotations

from .dictate import DICTATE_CODES
from .registry import LanguageError

# The 11 languages Oryva stores, with the code shared by TTS, translation and batch STT.
_BCP47: dict[str, str] = {
    "en": "en-IN",
    "hi": "hi-IN",
    "bn": "bn-IN",
    "ta": "ta-IN",
    "te": "te-IN",
    "kn": "kn-IN",
    "ml": "ml-IN",
    "mr": "mr-IN",
    "gu": "gu-IN",
    "pa": "pa-IN",
    "or": "od-IN",  # Odia: od-IN here, or-IN on Dictate
}

# Sarvam Content Studio / Dubbing supports 12 target languages. Note: Odia uses `or-IN` (same as Dictate,
# NOT `od-IN`) and Assamese (`as-IN`) is supported in Dubbing even though Oryva stores 11 reading languages.
DUBBING_CODES: dict[str, str] = {
    "en": "en-IN",
    "hi": "hi-IN",
    "bn": "bn-IN",
    "ta": "ta-IN",
    "te": "te-IN",
    "kn": "kn-IN",
    "ml": "ml-IN",
    "mr": "mr-IN",
    "gu": "gu-IN",
    "pa": "pa-IN",
    "or": "or-IN",
    "as": "as-IN",
}

API_CODES: dict[str, dict[str, str]] = {
    "tts": dict(_BCP47),
    "translate": dict(_BCP47),
    "transliterate": dict(_BCP47),
    "doc_ai": dict(_BCP47),
    "stt_batch": dict(_BCP47),
    "dictate": {k: DICTATE_CODES[k] for k in _BCP47},
    "dubbing": dict(DUBBING_CODES),
}

NO_CODE_APIS = frozenset({"chat", "prism"})


def api_code(api: str, language: str) -> str:
    """Sarvam language code for `language` on `api`. Raises LanguageError if that API does not take it."""
    if api in NO_CODE_APIS:
        raise ValueError(f"{api} takes no language code; set the language in the prompt")
    table = API_CODES.get(api)
    if table is None:
        raise ValueError(f"unknown API family: {api}")
    code = table.get(language)
    if code is None:
        raise LanguageError(
            f"{api}_language_unsupported",
            f"This feature is not available for language '{language}'.",
            language=language,
            details={"available_languages": sorted(table)},
        )
    return code
