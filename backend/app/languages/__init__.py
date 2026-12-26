"""Language registry and output validation for multilingual question generation."""

from .registry import (
    CHAT_ENDPOINT,
    CHAT_MODEL,
    REGISTRY,
    LanguageError,
    LanguageRegistry,
    LanguageSpec,
    SarvamSupport,
    ValidationConfig,
)
from .validation import (
    GeneratedQuestion,
    Issue,
    QualityReport,
    evaluate_question,
    passage_matches_language,
    register_validator,
    script_ratio,
)

__all__ = [
    "CHAT_ENDPOINT",
    "CHAT_MODEL",
    "REGISTRY",
    "GeneratedQuestion",
    "Issue",
    "LanguageError",
    "LanguageRegistry",
    "LanguageSpec",
    "QualityReport",
    "SarvamSupport",
    "ValidationConfig",
    "evaluate_question",
    "passage_matches_language",
    "register_validator",
    "script_ratio",
]
