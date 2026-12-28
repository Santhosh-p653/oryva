"""Request and response schemas. Responses never include hashes or secrets."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD = 10
MAX_PASSWORD = 128

FontFamily = Literal["system", "serif", "sans", "mono", "dyslexia"]
# Same codes as backend/app/languages/registry.py (a test keeps them in sync).
Language = Literal["en", "hi", "ta", "te", "kn", "ml", "bn", "mr", "gu", "pa", "or"]
Goal = Literal["general", "study", "work", "research"]
Orientation = Literal["auto", "portrait", "landscape"]
Theme = Literal["system", "light", "dark"]
Mode = Literal["paragraph", "rsvp"]
Purpose = Literal["practice", "calibration"]


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(max_length=320)
    password: str = Field(min_length=MIN_PASSWORD, max_length=MAX_PASSWORD)

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        value = value.strip().lower()
        if not EMAIL_RE.match(value):
            raise ValueError("Enter a valid email address.")
        return value


class LoginRequest(BaseModel):
    """Login does not enforce the length rule, so errors stay generic."""

    model_config = ConfigDict(extra="forbid")

    email: str = Field(max_length=320)
    password: str = Field(max_length=MAX_PASSWORD)


class UserOut(BaseModel):
    id: str
    email: str


class DeleteAccountIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: str = Field(min_length=1, max_length=MAX_PASSWORD)


class SettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language_preference: Language
    goal: Goal
    font_family: FontFamily
    font_size: int = Field(ge=14, le=36)
    line_height: float = Field(ge=1.2, le=2.4)
    letter_spacing: float = Field(ge=-0.05, le=0.3)
    orientation: Orientation
    theme: Theme
    default_mode: Mode
    target_wpm: int = Field(ge=50, le=1500)
    onboarding_completed: bool
    # Language for sentence translations and translated feedback (Mayura). Optional for older clients.
    support_language: Language = "en"


class SettingsOut(SettingsIn):
    model_config = ConfigDict(from_attributes=True, extra="ignore")


# --- reading (Phase 2) -------------------------------------------------------------------

from datetime import datetime  # noqa: E402

MIN_ACTIVE_MS = 1_000
MAX_ACTIVE_MS = 4 * 60 * 60 * 1_000  # 4 hours


class PassageSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    language: Language
    title: str
    word_count: int
    review_status: str


class PassageDetail(PassageSummary):
    text: str
    words: list[str]
    letter_count: int | None
    source_title: str
    source_author: str
    source_url: str
    license: str


class StartReadingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    passage_id: str = Field(min_length=1, max_length=64)
    mode: Mode
    purpose: Purpose = "practice"


class FinishReadingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    active_ms: int = Field(ge=MIN_ACTIVE_MS, le=MAX_ACTIVE_MS)
    # Required for RSVP (words actually shown). Paragraph mode always counts the whole passage.
    words_read: int | None = Field(default=None, ge=1)


class ReadingOut(BaseModel):
    id: str
    passage_id: str
    passage_title: str
    language: Language
    mode: Mode
    purpose: Purpose
    started_at: datetime
    finished_at: datetime | None
    active_ms: int | None
    words_read: int | None
    word_count: int
    wpm: float | None
    wpm_is_estimate: bool
    # Translation was used during this reading: not compared with or used for baselines.
    assisted: bool = False


# --- quizzes and baselines (Phase 3) -----------------------------------------------------

MAX_ANSWERS = 20


class QuestionOut(BaseModel):
    """Sent before answering: no answer key."""

    id: str
    prompt: str
    options: list[str]
    review_status: str


class QuizIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answers: dict[str, int] = Field(min_length=1, max_length=MAX_ANSWERS)


class AnswerReview(BaseModel):
    question_id: str
    chosen_index: int
    answer_index: int
    correct: bool


class BaselineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    language: Language
    wpm: float
    accuracy: float
    effective_wpm: float
    passages_used: int
    calibrated_at: datetime


class CalibrationProgress(BaseModel):
    language: Language
    needed: int
    done: int
    next_passage_id: str | None
    baseline: BaselineOut | None


class QuizResultOut(BaseModel):
    reading_session_id: str
    purpose: Purpose
    mode: Mode
    language: Language
    correct: int
    total: int
    accuracy: float
    wpm: float
    wpm_is_estimate: bool
    effective_wpm: float
    review: list[AnswerReview]
    baseline: BaselineOut | None
    # Change in Effective WPM against the baseline. Only for practice sessions in paragraph
    # mode, because the baseline is measured in paragraph mode (ADR-005).
    change_vs_baseline_percent: float | None
    calibration: CalibrationProgress | None
    assisted: bool = False
