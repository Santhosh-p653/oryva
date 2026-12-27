"""Aligns an oral-reading transcript to its passage. Pure code; no AI call (ADR-008).

Both texts are tokenised with the ADR-002 word rule (NFC, zero-width characters removed, whitespace tokens
with a letter, mark or number), then compared case-folded with punctuation stripped from token edges.
A word-level edit distance (Levenshtein) finds the cheapest alignment:
- matched: passage word read as written
- substituted: passage word read as a different word
- skipped: passage word not read
- inserted: extra word in the transcript (fillers, repeats)
Oral WPM = matched words / audio minutes. It is reported on its own and never feeds silent-reading WPM,
Effective WPM or baselines. Speech recognition errors count as substitutions, so the figure is a lower bound.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass

from .text_metrics import words

MAX_WORDS = 3000  # the matrix is words x words; curated passages are far shorter


def _key(token: str) -> str:
    start, end = 0, len(token)
    while start < end and unicodedata.category(token[start])[0] not in "LMN":
        start += 1
    while end > start and unicodedata.category(token[end - 1])[0] not in "LMN":
        end -= 1
    return token[start:end].casefold()


@dataclass(frozen=True)
class Alignment:
    total: int
    matched: int
    substituted: int
    skipped: int
    inserted: int

    def oral_wpm(self, audio_seconds: float) -> float:
        if audio_seconds <= 0:
            raise ValueError("audio_seconds must be positive")
        return round(self.matched / (audio_seconds / 60), 1)


def align(passage: str, transcript: str) -> Alignment:
    ref = [_key(t) for t in words(passage)]
    hyp = [_key(t) for t in words(transcript)]
    ref = [t for t in ref if t]
    hyp = [t for t in hyp if t]
    if len(ref) > MAX_WORDS or len(hyp) > MAX_WORDS:
        raise ValueError("text is too long to align")
    n, m = len(ref), len(hyp)
    # dist[i][j]: cost to align ref[:i] with hyp[:j]
    dist = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dist[i][0] = i
    for j in range(m + 1):
        dist[0][j] = j
    for i in range(1, n + 1):
        row, prev = dist[i], dist[i - 1]
        for j in range(1, m + 1):
            sub = prev[j - 1] + (ref[i - 1] != hyp[j - 1])
            row[j] = min(sub, prev[j] + 1, row[j - 1] + 1)
    matched = substituted = skipped = inserted = 0
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and dist[i][j] == dist[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]):
            if ref[i - 1] == hyp[j - 1]:
                matched += 1
            else:
                substituted += 1
            i, j = i - 1, j - 1
        elif i > 0 and dist[i][j] == dist[i - 1][j] + 1:
            skipped += 1
            i -= 1
        else:
            inserted += 1
            j -= 1
    return Alignment(n, matched, substituted, skipped, inserted)
