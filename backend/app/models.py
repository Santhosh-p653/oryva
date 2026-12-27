"""ORM models: users and sessions (Phase 1), reading (Phase 2), quizzes and baselines (Phase 3)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_id() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    settings: Mapped["UserSettings"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )


class UserSettings(Base):
    __tablename__ = "user_settings"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    language_preference: Mapped[str] = mapped_column(String(8), default="en")
    goal: Mapped[str] = mapped_column(String(16), default="general")
    font_family: Mapped[str] = mapped_column(String(16), default="system")
    font_size: Mapped[int] = mapped_column(Integer, default=20)
    line_height: Mapped[float] = mapped_column(Float, default=1.7)
    letter_spacing: Mapped[float] = mapped_column(Float, default=0.0)
    orientation: Mapped[str] = mapped_column(String(16), default="auto")
    theme: Mapped[str] = mapped_column(String(16), default="system")
    default_mode: Mapped[str] = mapped_column(String(16), default="paragraph")
    target_wpm: Mapped[int] = mapped_column(Integer, default=200)
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    # Language that sentence translations and translated feedback go into (Mayura, migration 0007).
    support_language: Mapped[str] = mapped_column(String(8), default="en")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    user: Mapped[User] = relationship(back_populates="settings")


class AuthSession(Base):
    """Server-side session. Only a SHA-256 hash of the cookie token is stored."""

    __tablename__ = "auth_sessions"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Passage(Base):
    """Curated reading text. Loaded from content/curated/passages.json."""

    __tablename__ = "passages"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    language: Mapped[str] = mapped_column(String(8), index=True)
    title: Mapped[str] = mapped_column(String(200))
    text: Mapped[str] = mapped_column(Text)
    word_count: Mapped[int] = mapped_column(Integer)
    letter_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_title: Mapped[str] = mapped_column(String(300))
    source_author: Mapped[str] = mapped_column(String(200))
    source_url: Mapped[str] = mapped_column(String(500))
    license: Mapped[str] = mapped_column(String(500))
    review_status: Mapped[str] = mapped_column(String(16))


class ReadingSession(Base):
    """One reading of a passage. WPM is stored when the session is finished."""

    __tablename__ = "reading_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    passage_id: Mapped[str] = mapped_column(ForeignKey("passages.id"))
    mode: Mapped[str] = mapped_column(String(16))
    # "practice" or "calibration". Calibration sessions feed the baseline (ADR-005).
    purpose: Mapped[str] = mapped_column(String(16), default="practice")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    active_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    words_read: Mapped[int | None] = mapped_column(Integer, nullable=True)
    wpm: Mapped[float | None] = mapped_column(Float, nullable=True)
    # True once the reader used translation during this reading. Assisted readings never feed baselines.
    assisted: Mapped[bool] = mapped_column(Boolean, default=False)

    passage: Mapped[Passage] = relationship()


class Question(Base):
    """Multiple-choice question for a passage. Loaded from content/curated/questions.json."""

    __tablename__ = "questions"

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    passage_id: Mapped[str] = mapped_column(ForeignKey("passages.id"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    prompt: Mapped[str] = mapped_column(Text)
    options: Mapped[list[str]] = mapped_column(JSON)
    answer_index: Mapped[int] = mapped_column(Integer)  # never sent to the browser before answering
    review_status: Mapped[str] = mapped_column(String(16))
    # Why the answer is right. Set for generated questions; curated questions have none.
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Which model wrote a generated question and with which prompt version (ADR-008). None for curated ones.
    model: Mapped[str | None] = mapped_column(String(64), nullable=True)
    prompt_version: Mapped[str | None] = mapped_column(String(32), nullable=True)


class QuizAttempt(Base):
    """Answers to a passage's questions after one reading session."""

    __tablename__ = "quiz_attempts"
    __table_args__ = (UniqueConstraint("reading_session_id", "kind", name="uq_quiz_attempt_session_kind"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    reading_session_id: Mapped[str] = mapped_column(ForeignKey("reading_sessions.id", ondelete="CASCADE"))
    # "immediate" now; "delayed_recall" is post-MVP.
    kind: Mapped[str] = mapped_column(String(16))
    answers: Mapped[dict[str, int]] = mapped_column(JSON)  # question id -> chosen option index
    correct: Mapped[int] = mapped_column(Integer)
    total: Mapped[int] = mapped_column(Integer)
    accuracy: Mapped[float] = mapped_column(Float)
    effective_wpm: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    reading_session: Mapped[ReadingSession] = relationship()


class PassageKeyIdea(Base):
    """A key idea of a passage, used as the reference for evaluating outlines, analogies and recall.

    Drafted by the model from the passage text and stored as UNREVIEWED until a person checks it (ADR-007).
    """

    __tablename__ = "passage_key_ideas"
    __table_args__ = (UniqueConstraint("passage_id", "position", name="uq_key_idea_passage_position"),)

    id: Mapped[str] = mapped_column(String(80), primary_key=True)  # "{passage_id}-k{position}"
    passage_id: Mapped[str] = mapped_column(ForeignKey("passages.id"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(16))  # central | supporting | evidence | concept
    text: Mapped[str] = mapped_column(Text)
    review_status: Mapped[str] = mapped_column(String(16))  # UNREVIEWED | reviewed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ActivityAttempt(Base):
    """One reader response to an active-learning activity, with its evaluation.

    `response_text` is written once and never updated. A revision is a new row pointing at the original.
    No audio is stored.
    """

    __tablename__ = "activity_attempts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    reading_session_id: Mapped[str] = mapped_column(
        ForeignKey("reading_sessions.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(String(16))  # outline | analogy | recall
    question_id: Mapped[str | None] = mapped_column(ForeignKey("questions.id"), nullable=True)
    concept_id: Mapped[str | None] = mapped_column(ForeignKey("passage_key_ideas.id"), nullable=True)
    concept_text: Mapped[str | None] = mapped_column(Text, nullable=True)  # the concept the reader chose or typed
    language: Mapped[str] = mapped_column(String(8))
    response_text: Mapped[str] = mapped_column(Text)
    input_method: Mapped[str] = mapped_column(String(8))  # text | voice
    raw_transcript: Mapped[str | None] = mapped_column(Text, nullable=True)
    dictate_degraded: Mapped[str | None] = mapped_column(String(32), nullable=True)
    revision_of: Mapped[str | None] = mapped_column(ForeignKey("activity_attempts.id"), nullable=True)
    evaluation: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    evaluation_status: Mapped[str] = mapped_column(String(8), default="pending")  # pending | ok | failed
    evaluation_error: Mapped[str | None] = mapped_column(String(64), nullable=True)  # error code only
    model: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Baseline(Base):
    """A reader's calibrated starting point for one language (ADR-005)."""

    __tablename__ = "baselines"
    __table_args__ = (UniqueConstraint("user_id", "language", name="uq_baseline_user_language"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    language: Mapped[str] = mapped_column(String(8))
    wpm: Mapped[float] = mapped_column(Float)
    accuracy: Mapped[float] = mapped_column(Float)
    effective_wpm: Mapped[float] = mapped_column(Float)
    passages_used: Mapped[int] = mapped_column(Integer)
    calibrated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AIUsage(Base):
    """One Sarvam call: what it was and what it cost. Never text, audio, prompts or the key (ADR-008)."""

    __tablename__ = "ai_usage"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    product: Mapped[str] = mapped_column(String(16))  # chat | prism | tts | translate | stt_batch | dictate
    model: Mapped[str] = mapped_column(String(64))
    units: Mapped[float] = mapped_column(Float)  # tokens, characters or audio seconds
    unit: Mapped[str] = mapped_column(String(8))  # tokens | chars | seconds
    cost_inr: Mapped[float] = mapped_column(Float)
    latency_ms: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(32))  # ok, or a short error code
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class ListeningSession(Base):
    """The reader listened to a passage read aloud (Bulbul). Never used for silent-reading WPM or baselines."""

    __tablename__ = "listening_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    passage_id: Mapped[str] = mapped_column(ForeignKey("passages.id"))
    speaker: Mapped[str] = mapped_column(String(64))
    pace: Mapped[float] = mapped_column(Float)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    listened_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)


class OralReading(Base):
    """The reader read a passage aloud; Saaras transcribed it and code aligned it to the passage.

    Oral WPM is its own number. It never feeds silent-reading WPM, Effective WPM or baselines. No audio is kept.
    """

    __tablename__ = "oral_readings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    passage_id: Mapped[str] = mapped_column(ForeignKey("passages.id"))
    status: Mapped[str] = mapped_column(String(16))  # processing | done | failed
    error: Mapped[str | None] = mapped_column(String(64), nullable=True)
    job_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    audio_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    words_total: Mapped[int | None] = mapped_column(Integer, nullable=True)
    words_matched: Mapped[int | None] = mapped_column(Integer, nullable=True)
    words_skipped: Mapped[int | None] = mapped_column(Integer, nullable=True)
    words_substituted: Mapped[int | None] = mapped_column(Integer, nullable=True)
    words_inserted: Mapped[int | None] = mapped_column(Integer, nullable=True)
    oral_wpm: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class TranslationCache(Base):
    """Mayura translations, reused instead of paying again. Keyed by a hash of source text and languages."""

    __tablename__ = "translation_cache"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)  # sha256 of model|source|target|text
    model: Mapped[str] = mapped_column(String(32))
    source_language: Mapped[str] = mapped_column(String(8))
    target_language: Mapped[str] = mapped_column(String(8))
    translated_text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
