"""Active-learning routes (Phase 5, ADR-007): reverse outline, analogy, recall, voice transcription.

Separate from the reading and quiz routes. The voice route only returns text; the activity routes only take
text, so voice processing and evaluation never call each other.

Errors are JSON: {"detail": message, "error": {"code", "message", "details"}}. `detail` keeps the shape the
existing frontend already reads.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app import repository as repo
from app.ai.sarvam import (
    GenerationStats,
    SarvamChatClient,
    SarvamDictateClient,
    SarvamError,
    SarvamRateLimitedError,
)
from app.ai.sarvam.decisions_client import SarvamDecisionsClient
from app.ai.sarvam.dictate_client import ALLOWED_AUDIO_TYPES
from app.ai.sarvam.limiter import family_limiter
from app.ai.sarvam.model_registry import GENERATION_MODELS
from app.ai.sarvam.usage import SARVAM_105B_PRICING, TOKEN_PRICING
from app.ai_usage import BudgetExceededError, bind_user, require_budget

OPEN_WEIGHT_MODELS = [m.id for m in GENERATION_MODELS.values() if m.family == "open_weight"]
from app.config import AINotConfiguredError, Settings
from app.languages import REGISTRY, LanguageError
from app.languages.dictate import DICTATE_CODES, dictate_code
from app.models import ActivityAttempt, PassageKeyIdea, Question, ReadingSession, User
from app.security import RateLimiter

from . import service
from .schemas import ActivityIn, ActivityOptionsOut, AttemptOut, ConceptOut, RecallQuestionOut, TranscriptionOut
from .service import PUBLIC_MESSAGES, ActivityError

MAX_UPLOAD_BYTES = 5_000_000  # a 30 s browser clip is far smaller; Sarvam's own cap is 10 MB


def _error_response(err: ActivityError) -> JSONResponse:
    headers = {"Retry-After": str(int(err.details["retry_after"]))} if err.details.get("retry_after") else None
    return JSONResponse(
        {"detail": err.message, "error": {"code": err.code, "message": err.message, "details": err.details}},
        status_code=err.status,
        headers=headers,
    )


def _language_error(err: LanguageError, status: int = 422) -> ActivityError:
    return ActivityError(status, err.code, err.message, **err.details)


def attempt_out(row: ActivityAttempt) -> AttemptOut:
    return AttemptOut(
        id=row.id,
        reading_session_id=row.reading_session_id,
        kind=row.kind,
        question_id=row.question_id,
        concept_id=row.concept_id,
        concept_text=row.concept_text,
        language=row.language,
        response_text=row.response_text,
        input_method=row.input_method,
        raw_transcript=row.raw_transcript,
        dictate_degraded=row.dictate_degraded,
        revision_of=row.revision_of,
        evaluation_status=row.evaluation_status,
        evaluation_error=row.evaluation_error,
        evaluation_message=PUBLIC_MESSAGES.get(row.evaluation_error or "", None) if row.evaluation_error else None,
        evaluation=row.evaluation,
        created_at=repo.as_utc(row.created_at),
    )


def register_active_learning(
    app: FastAPI,
    *,
    get_db: Callable[..., Any],
    current_user: Callable[..., Any],
    settings_provider: Callable[[], Settings],
) -> None:
    """Attach the routes and their state to the app. Tests replace the clients on `app.state`."""
    app.state.chat_client = None
    app.state.dictate_client = None
    # Prism screen before evaluation (ADR-008). Tests set this to a fake, or to False to turn it off.
    app.state.decisions_client = None
    app.state.limiter_evaluate = RateLimiter(limit=10, window=60)
    app.state.limiter_transcribe = RateLimiter(limit=20, window=60)
    app.state.evaluation_stats = GenerationStats()
    sink = getattr(app.state, "usage_recorder", None)

    def chat_client() -> SarvamChatClient:
        if app.state.chat_client is None:
            app.state.chat_client = SarvamChatClient(
                settings=settings_provider(),
                pricing=SARVAM_105B_PRICING,
                pricing_by_model=TOKEN_PRICING,
                limiter=family_limiter("chat"),
                limiters_by_model={m: family_limiter("open_weight") for m in OPEN_WEIGHT_MODELS},
                on_usage=sink,
            )
        return app.state.chat_client

    def dictate_client() -> SarvamDictateClient:
        if app.state.dictate_client is None:
            app.state.dictate_client = SarvamDictateClient(
                settings=settings_provider(), limiter=family_limiter("dictate"), on_usage=sink
            )
        return app.state.dictate_client

    def decisions_client() -> SarvamDecisionsClient | None:
        if app.state.decisions_client is False:
            return None
        if app.state.decisions_client is None:
            app.state.decisions_client = SarvamDecisionsClient(settings=settings_provider(), on_usage=sink)
        return app.state.decisions_client

    app.state.get_chat_client = chat_client
    app.state.get_decisions_client = decisions_client

    def over_budget(db: Session, user: User) -> bool:
        try:
            require_budget(db, user.id, getattr(app.state, "ai_budget_inr", 5.0), app.state.clock())
        except BudgetExceededError:
            return True
        return False

    app.add_exception_handler(ActivityError, lambda request, exc: _error_response(exc))
    router = APIRouter()

    def finished_reading(db: Session, user: User, session_id: str) -> ReadingSession:
        row = repo.get_reading_for_user(db, user.id, session_id)
        if row is None:
            raise ActivityError(404, "session_not_found", "Reading session not found.")
        if row.finished_at is None:
            raise ActivityError(409, "session_not_finished", "Finish reading before starting an activity.")
        return row

    def language_spec(reading: ReadingSession):
        try:
            return REGISTRY.require_available(reading.passage.language)
        except LanguageError as err:
            raise _language_error(err) from None

    def check_limit(limiter: RateLimiter, user: User) -> None:
        if not limiter.allow(user.id):
            raise ActivityError(429, "rate_limited", "Too many requests. Try again in a minute.", retry_after=60)

    @router.get("/api/reading-sessions/{session_id}/activities/options", response_model=ActivityOptionsOut)
    def options(session_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
        bind_user(user.id)
        reading = finished_reading(db, user, session_id)
        spec = language_spec(reading)
        ideas = service.key_ideas(db, reading.passage_id)
        error = None
        if not ideas and over_budget(db, user):
            error = "ai_budget_exceeded"
        elif not ideas:
            check_limit(app.state.limiter_evaluate, user)
            try:
                ideas = service.ensure_key_ideas(db, chat_client(), spec, reading, app.state.clock())
            except (AINotConfiguredError, SarvamError, LanguageError) as err:
                error = "key_ideas_unavailable" if isinstance(err, LanguageError) else service.failure_code(err)
        language = reading.passage.language
        return ActivityOptionsOut(
            reading_session_id=reading.id,
            passage_id=reading.passage_id,
            passage_title=reading.passage.title,
            language=language,
            outline_available=any(k.kind in service.REFERENCE_KINDS for k in ideas),
            key_ideas_review_status=ideas[0].review_status if ideas else None,
            key_ideas_error=error,
            # Only concepts are shown before answering. Outline key ideas stay hidden until feedback.
            concepts=[ConceptOut(id=k.id, text=k.text) for k in ideas if k.kind == "concept"],
            recall_questions=[RecallQuestionOut(id=q.id, prompt=q.prompt) for q in service.reviewed_questions(db, reading.passage_id)],
            voice_available=language in DICTATE_CODES,
            voice_language_code=DICTATE_CODES.get(language),
        )

    @router.post("/api/reading-sessions/{session_id}/transcribe", response_model=TranscriptionOut)
    async def transcribe(
        session_id: str, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)
    ):
        content_type = (request.headers.get("content-type") or "").split(";")[0].strip().lower()
        if content_type not in ALLOWED_AUDIO_TYPES:
            raise ActivityError(415, "audio_type_unsupported", "This recording format is not supported.")
        declared = request.headers.get("content-length")
        if declared and declared.isdigit() and int(declared) > MAX_UPLOAD_BYTES:
            raise ActivityError(413, "audio_too_large", "The recording is too long. Keep it under 30 seconds.")
        reading = finished_reading(db, user, session_id)
        try:
            code = dictate_code(reading.passage.language)
        except LanguageError as err:
            raise _language_error(err) from None
        check_limit(app.state.limiter_transcribe, user)
        bind_user(user.id)
        if await run_in_threadpool(over_budget, db, user):
            raise ActivityError(429, "ai_budget_exceeded", PUBLIC_MESSAGES["ai_budget_exceeded"])
        audio = await request.body()
        if len(audio) > MAX_UPLOAD_BYTES:
            raise ActivityError(413, "audio_too_large", "The recording is too long. Keep it under 30 seconds.")
        if not audio:
            raise ActivityError(422, "audio_empty", "The recording is empty. Try again.")
        try:
            result = await run_in_threadpool(
                dictate_client().transcribe, audio, content_type=content_type, language_code=code
            )
        except AINotConfiguredError:
            raise ActivityError(503, "ai_not_configured", "Voice input is not set up on this server. Type your answer.")
        except SarvamRateLimitedError as err:
            raise ActivityError(429, "rate_limited", err.public_message, retry_after=err.retry_after or 5)
        except SarvamError as err:
            raise ActivityError(502, "transcription_failed", "The recording could not be turned into text. Try again or type.")
        except ValueError:
            raise ActivityError(422, "audio_invalid", "The recording could not be used. Try again or type.")
        return TranscriptionOut(
            text=result.text,
            transcript=result.transcript,
            degraded=result.degraded,
            language=reading.passage.language,
            audio_seconds=result.audio_seconds,
        )

    def validate_links(db: Session, reading: ReadingSession, user: User, body: ActivityIn) -> str | None:
        """Check concept, question and revision belong here. Returns the concept text for analogies."""
        concept_text = None
        if body.kind == "analogy":
            if body.concept_id:
                idea = db.get(PassageKeyIdea, body.concept_id)
                if idea is None or idea.passage_id != reading.passage_id or idea.kind != "concept":
                    raise ActivityError(422, "concept_not_found", "That concept is not part of this passage.")
                concept_text = idea.text
            else:
                concept_text = body.concept_text.strip()
        if body.kind == "recall":
            q = db.get(Question, body.question_id)
            if q is None or q.passage_id != reading.passage_id or q.review_status != "reviewed":
                raise ActivityError(422, "question_not_found", "That question is not part of this passage.")
        if body.revision_of:
            original = service.get_attempt(db, user.id, body.revision_of)
            if (
                original is None
                or original.reading_session_id != reading.id
                or original.kind != body.kind
                or original.question_id != body.question_id
            ):
                raise ActivityError(422, "revision_not_found", "The answer you are revising was not found.")
        return concept_text

    @router.post("/api/reading-sessions/{session_id}/activities", response_model=AttemptOut, status_code=201)
    def submit(session_id: str, body: ActivityIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
        reading = finished_reading(db, user, session_id)
        spec = language_spec(reading)
        concept_text = validate_links(db, reading, user, body)
        check_limit(app.state.limiter_evaluate, user)
        now = app.state.clock()
        # Save the reader's words first, so a failed evaluation never loses them.
        attempt = ActivityAttempt(
            user_id=user.id,
            reading_session_id=reading.id,
            kind=body.kind,
            question_id=body.question_id,
            concept_id=body.concept_id,
            concept_text=concept_text,
            language=reading.passage.language,
            response_text=body.text,
            input_method=body.input_method,
            raw_transcript=body.raw_transcript,
            dictate_degraded=body.dictate_degraded,
            revision_of=body.revision_of,
            evaluation_status="pending",
            created_at=now,
        )
        db.add(attempt)
        db.commit()
        bind_user(user.id)
        if over_budget(db, user):
            service._fail(db, attempt, "ai_budget_exceeded", app.state.evaluation_stats, f"{body.kind}:{attempt.language}")
            return attempt_out(attempt)
        service.evaluate_attempt(
            db, attempt, reading, spec, chat_client, app.state.evaluation_stats, now, decisions=decisions_client()
        )
        return attempt_out(attempt)

    @router.post("/api/activities/{attempt_id}/evaluate", response_model=AttemptOut)
    def retry(attempt_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
        attempt = service.get_attempt(db, user.id, attempt_id)
        if attempt is None:
            raise ActivityError(404, "attempt_not_found", "Answer not found.")
        if attempt.evaluation_status == "ok":
            raise ActivityError(409, "already_evaluated", "This answer already has feedback.")
        reading = finished_reading(db, user, attempt.reading_session_id)
        spec = language_spec(reading)
        check_limit(app.state.limiter_evaluate, user)
        bind_user(user.id)
        if over_budget(db, user):
            raise ActivityError(429, "ai_budget_exceeded", PUBLIC_MESSAGES["ai_budget_exceeded"])
        service.evaluate_attempt(
            db, attempt, reading, spec, chat_client, app.state.evaluation_stats, app.state.clock(),
            decisions=decisions_client(),
        )
        return attempt_out(attempt)

    @router.get("/api/reading-sessions/{session_id}/activities", response_model=list[AttemptOut])
    def history(session_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
        reading = repo.get_reading_for_user(db, user.id, session_id)
        if reading is None:
            raise ActivityError(404, "session_not_found", "Reading session not found.")
        return [attempt_out(a) for a in service.list_attempts(db, user.id, reading.id)]

    app.include_router(router)
