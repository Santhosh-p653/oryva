"""Word counting and WPM, as decided in docs/adr/ADR-002-word-counting-and-wpm.md.

Words use the standard library only. Grapheme counting uses the `regex` package (ADR-002 addendum).
"""

from __future__ import annotations

import unicodedata

import regex

_GRAPHEME = regex.compile(r"\X")
TAMIL_BLOCK = range(0x0B80, 0x0C00)
# Zero-width characters that OCR and some editors insert. They are not part of any word.
_ZERO_WIDTH = {"\u200b", "\u200c", "\u200d", "\u2060", "\ufeff"}


def normalize(text: str) -> str:
    """NFC-normalize and drop zero-width characters."""
    text = unicodedata.normalize("NFC", text)
    return "".join(ch for ch in text if ch not in _ZERO_WIDTH)


def _has_word_char(token: str) -> bool:
    # Letters (L*), marks (M*) and numbers (N*) make a token a word.
    return any(unicodedata.category(ch)[0] in "LMN" for ch in token)


def words(text: str) -> list[str]:
    """Whitespace tokens after normalization, without standalone punctuation.

    Hyphenated words stay one token because only whitespace splits.
    """
    return [t for t in normalize(text).split() if _has_word_char(t)]


def word_count(text: str) -> int:
    return len(words(text))


def tamil_letter_count(text: str) -> int:
    """Secondary Tamil count: one per Tamil letter (uyir, mei or uyirmei).

    Each Tamil letter starts with exactly one base character of category Lo
    (vowel, consonant or aytham); vowel signs and the pulli are combining marks
    that attach to it. Counting those base characters gives the letter count.
    """
    return sum(
        1
        for ch in normalize(text)
        if ord(ch) in TAMIL_BLOCK and unicodedata.category(ch) == "Lo"
    )


def grapheme_count(text: str) -> int:
    """User-perceived characters (extended grapheme clusters) that contain a letter.

    Used for Indic scripts other than Tamil, where a base letter plus its vowel signs, virama
    and conjuncts form one visible unit. Spaces, punctuation and digits are not counted.
    """
    return sum(
        1
        for cluster in _GRAPHEME.findall(normalize(text))
        if any(unicodedata.category(ch)[0] == "L" for ch in cluster)
    )


def words_per_minute(words_read: int, active_ms: int) -> float:
    if active_ms <= 0:
        raise ValueError("active_ms must be positive")
    if words_read < 0:
        raise ValueError("words_read must not be negative")
    return words_read * 60_000 / active_ms
