"""Central language registry for question generation.

One place answers: which languages exist, whether Sarvam's `sarvam-105b` on
`POST /v2/chat/completions` is confirmed to handle each one, and how output in that
language is validated. Decisions and audit evidence: docs/adr/ADR-006-multilingual-generation.md.

Support status is per endpoint and model. A language listed for translation, speech or
document APIs says nothing about chat, so those lists are not evidence here.

Generation is available only for languages whose status is VERIFIED. To verify a language,
the user runs `scripts/verify_sarvam_languages.py`, then edits its entry below. All 11 languages
passed that probe on 2026-12-26.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

CHAT_MODEL = "sarvam-105b"
CHAT_ENDPOINT = "/v2/chat/completions"

# Names of validators in `validation.VALIDATORS`. A language can list its own.
DEFAULT_VALIDATORS = ("structure", "script", "function_words")


class SarvamSupport(str, Enum):
    VERIFIED = "verified"  # a real request on this model and endpoint returned the right script
    UNVERIFIED = "unverified"  # not named in the docs for chat, and not probed yet
    UNSUPPORTED = "unsupported"  # confirmed not to work on this model and endpoint


@dataclass(frozen=True)
class ValidationConfig:
    script_name: str
    script_ranges: tuple[tuple[int, int], ...]  # inclusive code point ranges
    min_script_ratio: float = 0.7  # share of letters in the expected script, generated text
    min_passage_script_ratio: float = 0.6  # same, for the stored passage
    # Weak signal for languages that share a script. Used for warnings only.
    function_words: frozenset[str] = frozenset()
    confusable_with: tuple[str, ...] = ()
    validators: tuple[str, ...] = DEFAULT_VALIDATORS


@dataclass(frozen=True)
class LanguageSpec:
    code: str  # the value stored in passages.language and user settings
    name: str
    native_name: str
    sarvam_code: str  # BCP-47 code. Chat takes no language code; kept for other Sarvam APIs
    sarvam_support: SarvamSupport
    support_evidence: str
    validation: ValidationConfig
    verified_on: str | None = None

    @property
    def generation_available(self) -> bool:
        return self.sarvam_support is SarvamSupport.VERIFIED

    @property
    def unavailable_reason(self) -> str | None:
        if self.generation_available:
            return None
        if self.sarvam_support is SarvamSupport.UNSUPPORTED:
            return f"{CHAT_MODEL} on {CHAT_ENDPOINT} does not support {self.name}."
        return (
            f"Support for {self.name} on {CHAT_MODEL} ({CHAT_ENDPOINT}) has not been verified yet."
        )


class LanguageError(Exception):
    """Structured, user-safe error. `to_dict()` is the body to return from an API."""

    def __init__(self, code: str, message: str, *, language: str | None, details: dict | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.language = language
        self.details = details or {}

    def to_dict(self) -> dict:
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "language": self.language,
                "details": self.details,
            }
        }


_LATIN = ((0x41, 0x5A), (0x61, 0x7A), (0xC0, 0x24F))
_PROBED = (
    "scripts/verify_sarvam_languages.py, run by the owner on 2026-12-26: a real sarvam-105b request on "
    "/v2/chat/completions returned a sentence that was 100% {script} script. Sentence-level script check only."
)
_LIVE_EN_TA = (
    "ADR-001: a real sarvam-105b request on /v2/chat/completions returned a {name} greeting "
    "(2026-12-25, scripts/verify_sarvam.py). Greeting-level check only."
)
PROBE_DATE = "2026-12-26"

_HINDI_WORDS = frozenset({"है", "हैं", "और", "में", "के", "नहीं", "था", "थी", "यह"})
_MARATHI_WORDS = frozenset({"आहे", "आणि", "मध्ये", "च्या", "नाही", "होता", "होती", "हा", "ही"})


def _indic(name, code, native, bcp47, script, lo, hi, **extra) -> LanguageSpec:
    return LanguageSpec(
        code=code,
        name=name,
        native_name=native,
        sarvam_code=bcp47,
        sarvam_support=SarvamSupport.VERIFIED,
        support_evidence=_PROBED.format(script=script),
        verified_on=PROBE_DATE,
        validation=ValidationConfig(script_name=script, script_ranges=((lo, hi),), **extra),
    )


def _build() -> dict[str, LanguageSpec]:
    specs = [
        LanguageSpec(
            code="en",
            name="English",
            native_name="English",
            sarvam_code="en-IN",
            sarvam_support=SarvamSupport.VERIFIED,
            support_evidence=_LIVE_EN_TA.format(name="English"),
            verified_on="2026-12-25",
            validation=ValidationConfig(
                script_name="Latin", script_ranges=_LATIN, min_script_ratio=0.9, min_passage_script_ratio=0.9
            ),
        ),
        _indic("Hindi", "hi", "हिन्दी", "hi-IN", "Devanagari", 0x0900, 0x097F,
               function_words=_HINDI_WORDS, confusable_with=("mr",)),
        LanguageSpec(
            code="ta",
            name="Tamil",
            native_name="தமிழ்",
            sarvam_code="ta-IN",
            sarvam_support=SarvamSupport.VERIFIED,
            support_evidence=_LIVE_EN_TA.format(name="Tamil"),
            verified_on="2026-12-25",
            validation=ValidationConfig(script_name="Tamil", script_ranges=((0x0B80, 0x0BFF),)),
        ),
        _indic("Telugu", "te", "తెలుగు", "te-IN", "Telugu", 0x0C00, 0x0C7F),
        _indic("Kannada", "kn", "ಕನ್ನಡ", "kn-IN", "Kannada", 0x0C80, 0x0CFF),
        _indic("Malayalam", "ml", "മലയാളം", "ml-IN", "Malayalam", 0x0D00, 0x0D7F),
        _indic("Bengali", "bn", "বাংলা", "bn-IN", "Bengali", 0x0980, 0x09FF),
        _indic("Marathi", "mr", "मराठी", "mr-IN", "Devanagari", 0x0900, 0x097F,
               function_words=_MARATHI_WORDS, confusable_with=("hi",)),
        _indic("Gujarati", "gu", "ગુજરાતી", "gu-IN", "Gujarati", 0x0A80, 0x0AFF),
        _indic("Punjabi", "pa", "ਪੰਜਾਬੀ", "pa-IN", "Gurmukhi", 0x0A00, 0x0A7F),
        # Odia is od-IN on most Sarvam APIs and or-IN on others (build-with-ai.md). Chat takes no code.
        _indic("Odia", "or", "ଓଡ଼ିଆ", "od-IN", "Odia", 0x0B00, 0x0B7F),
    ]
    return {s.code: s for s in specs}


@dataclass
class LanguageRegistry:
    _specs: dict[str, LanguageSpec] = field(default_factory=_build)

    def get(self, code: str) -> LanguageSpec | None:
        return self._specs.get(code)

    def all(self) -> list[LanguageSpec]:
        return list(self._specs.values())

    def available(self) -> list[LanguageSpec]:
        return [s for s in self._specs.values() if s.generation_available]

    def register(self, spec: LanguageSpec) -> None:
        """Add or replace a language. This is how a new language is added without touching callers."""
        self._specs[spec.code] = spec

    def require_available(self, code: str) -> LanguageSpec:
        """Return the spec, or raise a structured LanguageError."""
        spec = self.get(code)
        supported = [s.code for s in self.available()]
        if spec is None:
            raise LanguageError(
                "language_unknown",
                f"Language '{code}' is not in the language registry.",
                language=code,
                details={"available_languages": supported},
            )
        if not spec.generation_available:
            raise LanguageError(
                "language_not_supported"
                if spec.sarvam_support is SarvamSupport.UNSUPPORTED
                else "language_not_verified",
                spec.unavailable_reason or "",
                language=code,
                details={
                    "sarvam_support": spec.sarvam_support.value,
                    "model": CHAT_MODEL,
                    "endpoint": CHAT_ENDPOINT,
                    "available_languages": supported,
                },
            )
        return spec


REGISTRY = LanguageRegistry()
