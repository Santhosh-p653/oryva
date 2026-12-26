"""Output validation and language-specific quality evaluation.

Validators are small functions registered by name. A language lists the names it uses in
`ValidationConfig.validators`, so a language can add a check without changing the others.
A validator returns Issues. An "error" fails the question; a "warning" is reported only.

Checks here are structural and script-based. They catch output in the wrong language or
script (for example a Hindi passage that gets English questions). They cannot judge meaning
or grammar; that needs a native-speaker review.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Callable
from dataclasses import dataclass

from app.text_metrics import normalize, word_count

from .registry import REGISTRY, LanguageSpec

MAX_PROMPT_CHARS = 500  # same limit as content.QuestionIn
MAX_OPTION_CHARS = 200
MAX_EXPLANATION_CHARS = 600
MIN_PROMPT_WORDS = 3
MIN_OPTIONS, MAX_OPTIONS = 2, 6  # same range as content.QuestionIn


@dataclass(frozen=True)
class GeneratedQuestion:
    prompt: str
    options: tuple[str, ...]
    answer_index: int
    explanation: str


@dataclass(frozen=True)
class Issue:
    code: str
    severity: str  # "error" or "warning"
    field: str
    message: str


@dataclass(frozen=True)
class QualityReport:
    issues: tuple[Issue, ...] = ()
    min_script_ratio: float | None = None  # lowest share of expected-script letters over all fields

    @property
    def errors(self) -> tuple[Issue, ...]:
        return tuple(i for i in self.issues if i.severity == "error")

    @property
    def warnings(self) -> tuple[Issue, ...]:
        return tuple(i for i in self.issues if i.severity == "warning")

    @property
    def passed(self) -> bool:
        return not self.errors


Validator = Callable[[GeneratedQuestion, LanguageSpec], list[Issue]]
VALIDATORS: dict[str, Validator] = {}


def register_validator(name: str) -> Callable[[Validator], Validator]:
    def wrap(fn: Validator) -> Validator:
        VALIDATORS[name] = fn
        return fn

    return wrap


def script_ratio(text: str, spec: LanguageSpec) -> float | None:
    """Share of letters (and their combining marks) inside the expected script.

    Digits, spaces and punctuation are ignored. None when the text has no letters.
    """
    ranges = spec.validation.script_ranges
    letters = inside = 0
    for ch in normalize(text):
        if unicodedata.category(ch)[0] not in "LM":
            continue
        letters += 1
        cp = ord(ch)
        if any(lo <= cp <= hi for lo, hi in ranges):
            inside += 1
    return inside / letters if letters else None


def passage_matches_language(text: str, spec: LanguageSpec) -> bool:
    """True when the passage text is mostly in the script of the language it is labelled with."""
    ratio = script_ratio(text, spec)
    return ratio is not None and ratio >= spec.validation.min_passage_script_ratio


def _fields(q: GeneratedQuestion) -> list[tuple[str, str]]:
    out = [("prompt", q.prompt)]
    out += [(f"options[{i}]", o) for i, o in enumerate(q.options)]
    out.append(("explanation", q.explanation))
    return out


@register_validator("structure")
def _structure(q: GeneratedQuestion, spec: LanguageSpec) -> list[Issue]:
    issues: list[Issue] = []

    def err(code: str, field_name: str, message: str) -> None:
        issues.append(Issue(code, "error", field_name, message))

    if not q.prompt.strip():
        err("empty_field", "prompt", "The question is empty.")
    elif len(q.prompt) > MAX_PROMPT_CHARS:
        err("too_long", "prompt", f"The question is longer than {MAX_PROMPT_CHARS} characters.")
    elif word_count(q.prompt) < MIN_PROMPT_WORDS:
        err("too_short", "prompt", f"The question has fewer than {MIN_PROMPT_WORDS} words.")

    if not MIN_OPTIONS <= len(q.options) <= MAX_OPTIONS:
        err("option_count", "options", f"Expected {MIN_OPTIONS} to {MAX_OPTIONS} options.")
    cleaned = [normalize(o).strip() for o in q.options]
    if any(not o for o in cleaned):
        err("empty_field", "options", "An option is empty.")
    if len(set(cleaned)) != len(cleaned):
        err("duplicate_options", "options", "Options must be different from each other.")
    if any(len(o) > MAX_OPTION_CHARS for o in q.options):
        err("too_long", "options", f"An option is longer than {MAX_OPTION_CHARS} characters.")
    if not 0 <= q.answer_index < len(q.options):
        err("bad_answer_index", "answer_index", "The answer index is outside the options.")

    if not q.explanation.strip():
        err("empty_field", "explanation", "The explanation is empty.")
    elif len(q.explanation) > MAX_EXPLANATION_CHARS:
        err("too_long", "explanation", f"The explanation is longer than {MAX_EXPLANATION_CHARS} characters.")
    return issues


@register_validator("script")
def _script(q: GeneratedQuestion, spec: LanguageSpec) -> list[Issue]:
    issues: list[Issue] = []
    minimum = spec.validation.min_script_ratio
    for name, text in _fields(q):
        ratio = script_ratio(text, spec)
        if ratio is not None and ratio < minimum:
            issues.append(
                Issue(
                    "wrong_script",
                    "error",
                    name,
                    f"Only {ratio:.0%} of the letters are {spec.validation.script_name}; "
                    f"{spec.name} text needs at least {minimum:.0%}.",
                )
            )
    return issues


def _tokens(text: str) -> list[str]:
    out = []
    for token in normalize(text).split():
        token = token.strip("".join(ch for ch in token if unicodedata.category(ch)[0] not in "LMN"))
        if token:
            out.append(token)
    return out


@register_validator("function_words")
def _function_words(q: GeneratedQuestion, spec: LanguageSpec) -> list[Issue]:
    """Warn when common words of a language sharing this script outnumber ours (Hindi vs Marathi)."""
    own = spec.validation.function_words
    others: set[str] = set()
    for code in spec.validation.confusable_with:
        other = REGISTRY.get(code)
        if other is not None:
            others |= other.validation.function_words
    if not own or not others:
        return []
    tokens = [t for _, text in _fields(q) for t in _tokens(text)]
    own_hits = sum(t in own for t in tokens)
    other_hits = sum(t in others and t not in own for t in tokens)
    if other_hits >= 2 and other_hits > own_hits:
        return [
            Issue(
                "possible_language_confusion",
                "warning",
                "question",
                f"Common words of a related language outnumber {spec.name} ones "
                f"({other_hits} against {own_hits}). Weak signal; have a native speaker check.",
            )
        ]
    return []


def evaluate_question(q: GeneratedQuestion, spec: LanguageSpec) -> QualityReport:
    issues: list[Issue] = []
    for name in spec.validation.validators:
        validator = VALIDATORS.get(name)
        if validator is None:
            raise ValueError(f"Unknown validator '{name}' for language '{spec.code}'")
        issues.extend(validator(q, spec))
    ratios = [r for _, t in _fields(q) if (r := script_ratio(t, spec)) is not None]
    return QualityReport(issues=tuple(issues), min_script_ratio=min(ratios) if ratios else None)
