"""Language codes for Sarvam Dictate (`POST /v2/dictate`).

Separate from the chat registry on purpose: support for one Sarvam API does not imply support for another
(ADR-006), and the codes differ (Odia is `or-IN` here, `od-IN` elsewhere; see build-with-ai.md).

Source: https://docs.sarvam.ai/api/api-guides-tutorials/dictate/how-to/audio-and-languages (checked 2026-12-26).
These are the 23 languages the docs list for Dictate. This is documentation, not a live check.
Keys are the short codes stored in `passages.language`.
"""

from __future__ import annotations

from .registry import LanguageError

DICTATE_CODES: dict[str, str] = {
    "as": "as-IN",  # Assamese
    "bn": "bn-IN",  # Bengali
    "brx": "brx-IN",  # Bodo
    "doi": "doi-IN",  # Dogri
    "en": "en-IN",  # English (India)
    "gu": "gu-IN",  # Gujarati
    "hi": "hi-IN",  # Hindi
    "kn": "kn-IN",  # Kannada
    "ks": "ks-IN",  # Kashmiri
    "kok": "kok-IN",  # Konkani
    "mai": "mai-IN",  # Maithili
    "ml": "ml-IN",  # Malayalam
    "mni": "mni-IN",  # Manipuri
    "mr": "mr-IN",  # Marathi
    "ne": "ne-IN",  # Nepali
    "or": "or-IN",  # Odia
    "pa": "pa-IN",  # Punjabi
    "sa": "sa-IN",  # Sanskrit
    "sat": "sat-IN",  # Santali
    "sd": "sd-IN",  # Sindhi
    "ta": "ta-IN",  # Tamil
    "te": "te-IN",  # Telugu
    "ur": "ur-IN",  # Urdu
}


def dictate_code(language: str) -> str:
    """Dictate `language_code` for a stored language. Never `auto`: a wrong guess changes the text silently."""
    code = DICTATE_CODES.get(language)
    if code is None:
        raise LanguageError(
            "dictate_language_unsupported",
            f"Voice input is not available for language '{language}'. Type the answer instead.",
            language=language,
            details={"voice_languages": sorted(DICTATE_CODES)},
        )
    return code
