"""Request and response models for the active-learning API (Phase 5, ADR-007)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.ai.sarvam.evaluation import MAX_READER_CHARS

ActivityKind = Literal["outline", "analogy", "recall"]
DictateDegraded = Literal["llm_timeout", "llm_error", "llm_guard_failed", "llm_context_limit", "asr_error", "asr_timeout"]


class ActivityIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: ActivityKind
    text: str = Field(min_length=1, max_length=MAX_READER_CHARS)
    input_method: Literal["text", "voice"] = "text"
    raw_transcript: str | None = Field(default=None, max_length=2 * MAX_READER_CHARS)
    dictate_degraded: DictateDegraded | None = None
    concept_id: str | None = Field(default=None, max_length=80)
    concept_text: str | None = Field(default=None, min_length=1, max_length=300)
    question_id: str | None = Field(default=None, max_length=80)
    revision_of: str | None = Field(default=None, max_length=36)

    @field_validator("text")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Write or say an answer before submitting.")
        return value

    @model_validator(mode="after")
    def _shape(self) -> "ActivityIn":
        if self.input_method == "text" and (self.raw_transcript is not None or self.dictate_degraded is not None):
            raise ValueError("A transcript is only sent with voice input.")
        if self.kind == "outline" and (self.concept_id or self.concept_text or self.question_id):
            raise ValueError("An outline takes no concept or question.")
        if self.kind == "analogy":
            if self.question_id:
                raise ValueError("An analogy takes no question.")
            if bool(self.concept_id) == bool(self.concept_text and self.concept_text.strip()):
                raise ValueError("Choose one concept, or type your own, for the analogy.")
        if self.kind == "recall":
            if not self.question_id or self.concept_id or self.concept_text:
                raise ValueError("A recall answer needs a question and no concept.")
        return self


class ConceptOut(BaseModel):
    id: str
    text: str


class RecallQuestionOut(BaseModel):
    id: str
    prompt: str


class ActivityOptionsOut(BaseModel):
    reading_session_id: str
    passage_id: str
    passage_title: str
    language: str
    outline_available: bool
    key_ideas_review_status: str | None  # UNREVIEWED until a person checks the draft
    key_ideas_error: str | None  # error code when the draft could not be made
    concepts: list[ConceptOut]
    recall_questions: list[RecallQuestionOut]
    voice_available: bool
    voice_language_code: str | None


class TranscriptionOut(BaseModel):
    text: str
    transcript: str
    degraded: str | None
    language: str
    audio_seconds: float


class AttemptOut(BaseModel):
    id: str
    reading_session_id: str
    kind: ActivityKind
    question_id: str | None
    concept_id: str | None
    concept_text: str | None
    language: str
    response_text: str
    input_method: str
    raw_transcript: str | None
    dictate_degraded: str | None
    revision_of: str | None
    evaluation_status: Literal["pending", "ok", "failed"]
    evaluation_error: str | None
    evaluation_message: str | None
    evaluation: dict | None
    created_at: datetime
