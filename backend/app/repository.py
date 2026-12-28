"""Data access. All queries are parameterized through SQLAlchemy."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .models import (
    AIUsage,
    ActivityAttempt,
    AuthSession,
    Baseline,
    ListeningSession,
    OralReading,
    QuizAttempt,
    ReadingSession,
    User,
    UserSettings,
    utcnow,
)
from .security import token_digest


class EmailTakenError(Exception):
    pass


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def get_user(db: Session, user_id: str) -> User | None:
    return db.get(User, user_id)


def create_user(db: Session, email: str, password_hash: str) -> User:
    user = User(email=email, password_hash=password_hash)
    user.settings = UserSettings()
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise EmailTakenError from exc
    return user


def delete_user(db: Session, user_id: str) -> bool:
    """Delete a user and all user-owned rows explicitly (works even when SQLite FK cascades are off)."""
    user = db.get(User, user_id)
    if user is None:
        return False
    for model in (
        AIUsage,
        OralReading,
        ListeningSession,
        ActivityAttempt,
        QuizAttempt,
        Baseline,
        ReadingSession,
        AuthSession,
        UserSettings,
    ):
        db.execute(delete(model).where(model.user_id == user_id))
    db.execute(delete(User).where(User.id == user_id))
    db.commit()
    return True


def get_settings(db: Session, user_id: str) -> UserSettings | None:
    return db.get(UserSettings, user_id)


def update_settings(db: Session, user_id: str, values: dict) -> UserSettings:
    settings = db.get(UserSettings, user_id)
    for key, value in values.items():
        setattr(settings, key, value)
    db.commit()
    return settings


def reset_settings(db: Session, user_id: str) -> UserSettings:
    """Resets display settings only. Language, goal, mode, target WPM and onboarding stay."""
    return update_settings(db, user_id, {k: DEFAULTS[k] for k in TYPOGRAPHY_FIELDS})


TYPOGRAPHY_FIELDS = ("font_family", "font_size", "line_height", "letter_spacing", "orientation", "theme")


DEFAULTS = {
    "language_preference": "en",
    "goal": "general",
    "font_family": "system",
    "font_size": 20,
    "line_height": 1.7,
    "letter_spacing": 0.0,
    "orientation": "auto",
    "theme": "system",
    "default_mode": "paragraph",
    "target_wpm": 200,
    "onboarding_completed": False,
}


def create_session(db: Session, user_id: str, token: str, days: int) -> None:
    db.add(
        AuthSession(
            token_hash=token_digest(token),
            user_id=user_id,
            expires_at=utcnow() + timedelta(days=days),
        )
    )
    db.commit()


def get_user_for_token(db: Session, token: str) -> User | None:
    row = db.get(AuthSession, token_digest(token))
    if row is None:
        return None
    expires = row.expires_at
    if expires.tzinfo is None:  # SQLite returns naive datetimes
        expires = expires.replace(tzinfo=timezone.utc)
    if expires <= datetime.now(timezone.utc):
        db.delete(row)
        db.commit()
        return None
    return db.get(User, row.user_id)


def delete_session(db: Session, token: str) -> None:
    db.execute(delete(AuthSession).where(AuthSession.token_hash == token_digest(token)))
    db.commit()


# --- reading (Phase 2) -------------------------------------------------------------------

from .models import Passage, ReadingSession  # noqa: E402


def as_utc(value: datetime) -> datetime:
    """SQLite returns naive datetimes; they are stored as UTC."""
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def list_passages(db: Session, language: str | None = None) -> list[Passage]:
    query = select(Passage).order_by(Passage.language, Passage.title)
    if language:
        query = query.where(Passage.language == language)
    return list(db.scalars(query))


def get_passage(db: Session, passage_id: str) -> Passage | None:
    return db.get(Passage, passage_id)


def start_reading(
    db: Session, user_id: str, passage_id: str, mode: str, now: datetime, purpose: str = "practice"
) -> ReadingSession:
    row = ReadingSession(user_id=user_id, passage_id=passage_id, mode=mode, purpose=purpose, started_at=now)
    db.add(row)
    db.commit()
    return row


def get_reading_for_user(db: Session, user_id: str, session_id: str) -> ReadingSession | None:
    """Returns the session only if it belongs to the user."""
    return db.scalar(
        select(ReadingSession).where(ReadingSession.id == session_id, ReadingSession.user_id == user_id)
    )


def finish_reading(
    db: Session, row: ReadingSession, now: datetime, active_ms: int, words_read: int, wpm: float
) -> ReadingSession:
    row.finished_at = now
    row.active_ms = active_ms
    row.words_read = words_read
    row.wpm = wpm
    db.commit()
    return row


def reading_history(db: Session, user_id: str, limit: int = 20) -> list[ReadingSession]:
    query = (
        select(ReadingSession)
        .where(ReadingSession.user_id == user_id, ReadingSession.finished_at.is_not(None))
        .order_by(ReadingSession.finished_at.desc())
        .limit(limit)
    )
    return list(db.scalars(query))


# --- quizzes and baselines (Phase 3) -----------------------------------------------------

from .models import Baseline, Question, QuizAttempt  # noqa: E402


class QuizExistsError(Exception):
    pass


def list_questions(db: Session, passage_id: str) -> list[Question]:
    """Curated questions only. Model-generated questions (model set) never enter quizzes or baselines."""
    query = (
        select(Question)
        .where(Question.passage_id == passage_id, Question.model.is_(None))
        .order_by(Question.position)
    )
    return list(db.scalars(query))


def list_generated_questions(db: Session, passage_id: str) -> list[Question]:
    query = (
        select(Question)
        .where(Question.passage_id == passage_id, Question.model.is_not(None))
        .order_by(Question.position)
    )
    return list(db.scalars(query))


def save_generated_questions(db: Session, passage_id: str, candidates) -> list[Question]:
    """Store pipeline candidates as UNREVIEWED questions with their model and prompt version (ADR-008)."""
    import hashlib

    position = db.scalar(select(func.max(Question.position)).where(Question.passage_id == passage_id)) or 0
    rows = []
    for c in candidates:
        digest = hashlib.sha256(f"{c.model}|{c.question.prompt}".encode()).hexdigest()[:10]
        qid = f"{passage_id}-g-{digest}"[:80]
        if db.get(Question, qid) is not None:
            continue
        position += 1
        row = Question(
            id=qid,
            passage_id=passage_id,
            position=position,
            prompt=c.question.prompt,
            options=list(c.question.options),
            answer_index=c.question.answer_index,
            review_status="UNREVIEWED",
            explanation=c.question.explanation,
            model=c.model,
            prompt_version=c.prompt_version,
        )
        db.add(row)
        rows.append(row)
    db.commit()
    return rows


def passage_ids_with_questions(db: Session, language: str) -> list[str]:
    query = (
        select(Passage.id)
        .join(Question, Question.passage_id == Passage.id)
        .where(Passage.language == language, Question.model.is_(None))
        .group_by(Passage.id)
        .order_by(Passage.title)
    )
    return list(db.scalars(query))


def get_quiz(db: Session, reading_session_id: str, kind: str = "immediate") -> QuizAttempt | None:
    return db.scalar(
        select(QuizAttempt).where(QuizAttempt.reading_session_id == reading_session_id, QuizAttempt.kind == kind)
    )


def create_quiz(db: Session, **values) -> QuizAttempt:
    row = QuizAttempt(**values)
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:  # two submissions for the same session at once
        db.rollback()
        raise QuizExistsError from exc
    return row


def calibration_attempts(db: Session, user_id: str, language: str) -> list[QuizAttempt]:
    """Immediate quizzes on the user's calibration sessions in one language."""
    query = (
        select(QuizAttempt)
        .join(ReadingSession, QuizAttempt.reading_session_id == ReadingSession.id)
        .join(Passage, ReadingSession.passage_id == Passage.id)
        .where(
            QuizAttempt.user_id == user_id,
            QuizAttempt.kind == "immediate",
            ReadingSession.purpose == "calibration",
            # Readings where the reader used translation are excluded from baselines (ADR-008).
            ReadingSession.assisted.is_(False),
            Passage.language == language,
        )
    )
    return list(db.scalars(query))


def get_baseline(db: Session, user_id: str, language: str) -> Baseline | None:
    return db.scalar(select(Baseline).where(Baseline.user_id == user_id, Baseline.language == language))


def list_baselines(db: Session, user_id: str) -> list[Baseline]:
    return list(db.scalars(select(Baseline).where(Baseline.user_id == user_id).order_by(Baseline.language)))


def save_baseline(db: Session, user_id: str, language: str, now: datetime, **values) -> Baseline:
    row = get_baseline(db, user_id, language)
    if row is None:
        row = Baseline(user_id=user_id, language=language)
        db.add(row)
    for key, value in values.items():
        setattr(row, key, value)
    row.calibrated_at = now
    db.commit()
    return row
