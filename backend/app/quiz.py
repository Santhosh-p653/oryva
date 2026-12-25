"""Quiz scoring, Effective WPM and baseline rules (ADR-005). Pure functions, no database."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from statistics import mean, median

CALIBRATION_PASSAGES = 3  # distinct passages needed for a baseline, per language


@dataclass(frozen=True)
class QuestionKey:
    id: str
    answer_index: int
    option_count: int


@dataclass(frozen=True)
class Review:
    question_id: str
    chosen_index: int
    answer_index: int

    @property
    def correct(self) -> bool:
        return self.chosen_index == self.answer_index


class AnswerError(ValueError):
    """The submitted answers do not match the passage's questions."""


def score(questions: Sequence[QuestionKey], answers: dict[str, int]) -> list[Review]:
    """Every question must be answered exactly once with a valid option."""
    expected = {q.id for q in questions}
    if set(answers) != expected:
        raise AnswerError("Answer every question of this passage, and only those.")
    reviews = []
    for q in questions:
        chosen = answers[q.id]
        if not 0 <= chosen < q.option_count:
            raise AnswerError("An answer refers to an option that does not exist.")
        reviews.append(Review(q.id, chosen, q.answer_index))
    return reviews


def accuracy(reviews: Sequence[Review]) -> float:
    if not reviews:
        raise AnswerError("There are no questions to score.")
    return sum(r.correct for r in reviews) / len(reviews)


def effective_wpm(wpm: float, acc: float) -> float:
    """Effective WPM = WPM x accuracy (ADR-005)."""
    return round(wpm * acc, 1)


@dataclass(frozen=True)
class CalibrationResult:
    passage_id: str
    wpm: float
    accuracy: float
    effective_wpm: float
    at: datetime


@dataclass(frozen=True)
class BaselineValues:
    wpm: float
    accuracy: float
    effective_wpm: float
    passages_used: int


def latest_per_passage(results: Iterable[CalibrationResult]) -> list[CalibrationResult]:
    """Newest result for each passage, newest first."""
    latest: dict[str, CalibrationResult] = {}
    for r in results:
        if r.passage_id not in latest or r.at > latest[r.passage_id].at:
            latest[r.passage_id] = r
    return sorted(latest.values(), key=lambda r: r.at, reverse=True)


def compute_baseline(results: Iterable[CalibrationResult]) -> BaselineValues | None:
    """Median WPM and Effective WPM, mean accuracy, over the newest result on each of the
    3 most recently calibrated passages. None until 3 distinct passages are done."""
    used = latest_per_passage(results)[:CALIBRATION_PASSAGES]
    if len(used) < CALIBRATION_PASSAGES:
        return None
    return BaselineValues(
        wpm=round(median(r.wpm for r in used), 1),
        accuracy=round(mean(r.accuracy for r in used), 4),
        effective_wpm=round(median(r.effective_wpm for r in used), 1),
        passages_used=len(used),
    )


def change_percent(value: float, baseline: float) -> float | None:
    if baseline <= 0:
        return None
    return round((value - baseline) / baseline * 100, 1)
