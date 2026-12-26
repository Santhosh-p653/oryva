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
