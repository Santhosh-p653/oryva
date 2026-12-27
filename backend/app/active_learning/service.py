"""Active-learning logic: key ideas, attempts and evaluation. No HTTP here; the router maps errors.

Reads Passage, Question and ReadingSession; never writes them. Never touches quiz attempts or baselines.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.ai.sarvam import GenerationStats, SarvamChatClient, SarvamError, SarvamRateLimitedError
from app.ai.sarvam.decisions_client import SarvamDecisionsClient
from app.ai.sarvam.evaluation import Evaluator, Reference, draft_key_ideas
from app.ai.sarvam.screening import screen_answer
from app.config import AINotConfiguredError
from app.languages import LanguageError, LanguageSpec
from app.models import ActivityAttempt, PassageKeyIdea, Question, ReadingSession

REFERENCE_KINDS = ("central", "supporting", "evidence")

PUBLIC_MESSAGES = {
    "ai_not_configured": "AI feedback is not set up on this server yet. Your answer is saved.",
    "rate_limited": "The AI service is busy. Your answer is saved; try again in a moment.",
    "evaluation_unavailable": "The AI service could not give feedback right now. Your answer is saved; try again.",
    "evaluation_invalid": "The AI feedback could not be checked against the passage. Your answer is saved; try again.",
    "key_ideas_unavailable": "The passage's key ideas could not be prepared. Your answer is saved; try again.",
    "answer_off_topic": (
        "Your answer does not seem to be about this passage, so no feedback was asked for. "
        "Your answer is saved; revise it to talk about the passage."
    ),
    "answer_instructs_ai": (
        "Your answer looks like instructions to the AI rather than an answer, so no feedback was asked for. "
        "Your answer is saved; revise it in your own words."
    ),
    "ai_budget_exceeded": "Today's AI allowance is used up. Your answer is saved; try again tomorrow.",
}


class ActivityError(Exception):
    """A structured, user-safe failure. The router turns it into a JSON error."""

    def __init__(self, status: int, code: str, message: str, **details) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details


def failure_code(err: Exception) -> str:
    if isinstance(err, AINotConfiguredError):
        return "ai_not_configured"
    if isinstance(err, SarvamRateLimitedError):
        return "rate_limited"
    if isinstance(err, SarvamError):
        return "evaluation_unavailable"
    if isinstance(err, LanguageError):
        return "evaluation_invalid" if err.code == "evaluation_invalid" else err.code
    raise err


def key_ideas(db: Session, passage_id: str) -> list[PassageKeyIdea]:
    query = select(PassageKeyIdea).where(PassageKeyIdea.passage_id == passage_id).order_by(PassageKeyIdea.position)
    return list(db.scalars(query))


def ensure_key_ideas(
    db: Session, client: SarvamChatClient, spec: LanguageSpec, reading: ReadingSession, now: datetime
) -> list[PassageKeyIdea]:
    """Return the passage's key ideas, drafting and storing them once if there are none."""
    existing = key_ideas(db, reading.passage_id)
    if existing:
        return existing
    drafts, _ = draft_key_ideas(client, spec, reading.passage.text)
    for position, draft in enumerate(drafts, start=1):
        db.add(
            PassageKeyIdea(
                id=f"{reading.passage_id}-k{position}",
                passage_id=reading.passage_id,
                position=position,
                kind=draft.kind,
                text=draft.text,
                review_status="UNREVIEWED",
                created_at=now,
            )
        )
    try:
        db.commit()
    except IntegrityError:  # another request stored them first; use those
        db.rollback()
    return key_ideas(db, reading.passage_id)


def reviewed_questions(db: Session, passage_id: str) -> list[Question]:
    query = (
        select(Question)
        .where(Question.passage_id == passage_id, Question.review_status == "reviewed")
        .order_by(Question.position)
    )
    return list(db.scalars(query))


def get_attempt(db: Session, user_id: str, attempt_id: str) -> ActivityAttempt | None:
    return db.scalar(select(ActivityAttempt).where(ActivityAttempt.id == attempt_id, ActivityAttempt.user_id == user_id))


def list_attempts(db: Session, user_id: str, reading_session_id: str) -> list[ActivityAttempt]:
    query = (
        select(ActivityAttempt)
        .where(ActivityAttempt.user_id == user_id, ActivityAttempt.reading_session_id == reading_session_id)
        .order_by(ActivityAttempt.created_at.desc(), ActivityAttempt.id)
    )
    return list(db.scalars(query))


def evaluate_attempt(
    db: Session,
    attempt: ActivityAttempt,
    reading: ReadingSession,
    spec: LanguageSpec,
    client_factory: Callable[[], SarvamChatClient],
    stats: GenerationStats,
    now: datetime,
    decisions: SarvamDecisionsClient | None = None,
) -> ActivityAttempt:
    """Evaluate a saved attempt and store the result or the failure code. Never changes response_text.

    With a Prism client, the answer is screened first; a flagged answer gets a clear message and no chat call.
    """
    stat_key = f"{attempt.kind}:{attempt.language}"
    if decisions is not None:
        flag = screen_answer(decisions, reading.passage.text, attempt.response_text).flag
        if flag:
            return _fail(db, attempt, flag, stats, stat_key)
    try:
        client = client_factory()
        passage = reading.passage.text
        question = None
        concept = None
        if attempt.kind == "recall":
            q = db.get(Question, attempt.question_id)
            question = q.prompt
            references = [Reference(q.id, "expected answer", q.options[q.answer_index])]
        else:
            ideas = ensure_key_ideas(db, client, spec, reading, now)
            references = [Reference(k.id, k.kind, k.text) for k in ideas if k.kind in REFERENCE_KINDS]
            if attempt.kind == "analogy":
                concept = attempt.concept_text
        outcome = Evaluator(client).evaluate(
            attempt.kind, spec, passage, references, attempt.response_text, concept=concept, question=question
        )
    except LanguageError as err:
        code = "key_ideas_unavailable" if attempt.kind != "recall" and not key_ideas(db, reading.passage_id) else failure_code(err)
        return _fail(db, attempt, code, stats, stat_key)
    except (AINotConfiguredError, SarvamError) as err:
        code = failure_code(err)
        return _fail(db, attempt, code, stats, stat_key)

    attempt.evaluation = outcome.result
    attempt.evaluation_status = "ok"
    attempt.evaluation_error = None
    attempt.model = outcome.chat.model
    db.commit()
    stats.record_success(stat_key)
    return attempt


def _fail(db: Session, attempt: ActivityAttempt, code: str, stats: GenerationStats, stat_key: str) -> ActivityAttempt:
    attempt.evaluation_status = "failed"
    attempt.evaluation_error = code
    db.commit()
    stats.record_failure(stat_key, code)
    return attempt
