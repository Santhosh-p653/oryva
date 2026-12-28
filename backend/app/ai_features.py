"""Routes for the Sarvam products added in ADR-008: listening (Bulbul), oral reading (Saaras batch),
translation (Mayura), AI-drafted questions (sarvam-105b + open-weight + Prism) and the usage summary.

Rules kept here:
- Listening and oral readings are their own tables. They never feed silent-reading WPM, Effective WPM or
  baselines. Any translation marks the reading session `assisted`, which keeps it out of baselines.
- Generated questions are UNREVIEWED, carry their model and prompt version, and never enter quizzes.
- Every call is under the per-user daily budget and is written to ai_usage. Audio is not stored except
  the text-to-speech cache, which holds only audio made from passage or feedback text.
Errors use the active-learning shape: {"detail", "error": {"code", "message", "details"}}.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, FastAPI, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from . import repository as repo
from .active_learning.service import ActivityError
from .ai.sarvam import SarvamError, SarvamRateLimitedError
from .ai.sarvam.doc_ai_client import DOC_AI_MODEL, SarvamDocAIClient
from .ai.sarvam.dubbing_client import ALLOWED_EXPORTS as DUB_EXPORTS
from .ai.sarvam.dubbing_client import DUBBING_MODEL, SarvamDubbingClient
from .ai.sarvam.generation_pipeline import CheckedQuestionPipeline
from .ai.sarvam.samvaad_client import SamvaadClient
from .ai.sarvam.stt_client import SarvamBatchSTTClient
from .ai.sarvam.translate_client import MAX_CHARS as TRANSLATE_MAX_CHARS
from .ai.sarvam.translate_client import TRANSLATE_MODEL, SarvamTranslateClient
from .ai.sarvam.transliterate_client import MAX_CHARS as TRANSLITERATE_MAX_CHARS
from .ai.sarvam.transliterate_client import SarvamTransliterateClient
from .ai.sarvam.tts_client import MAX_PACE, MIN_PACE, SPEAKERS, TTS_MODEL, SarvamTTSClient
from .ai.sarvam.usage import product_cost_inr
from .ai_usage import BudgetExceededError, bind_user, require_budget, usage_summary
from .config import AINotConfiguredError, Settings
from .languages import LanguageError
from .languages.codes import API_CODES
from .models import ActivityAttempt, ListeningSession, OralReading, Passage, ReadingSession, TranslationCache, User
from .oral_reading import align
from .security import RateLimiter
from .text_metrics import normalize

logger = logging.getLogger("oryva")

ORAL_MAX_BYTES = 20_000_000
ORAL_MIN_MS, ORAL_MAX_MS = 5_000, 15 * 60 * 1000
ORAL_AUDIO_TYPES = {"audio/webm": ".webm", "audio/ogg": ".ogg", "audio/wav": ".wav", "audio/x-wav": ".wav",
                    "audio/mpeg": ".mp3", "audio/mp4": ".m4a"}
DOC_MAX_BYTES = 5_000_000
DOC_TYPES = {
    "application/pdf": ".pdf",
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/tiff": ".tiff",
}
DUB_MAX_BYTES = 25_000_000
DUB_TYPES = {
    "video/mp4": ".mp4",
    "video/webm": ".webm",
    "audio/mpeg": ".mp3",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
    "audio/mp4": ".m4a",
}
DUB_JOB_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


class ListenIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    passage_id: str = Field(min_length=1, max_length=64)
    pace: float = Field(default=1.0, ge=MIN_PACE, le=MAX_PACE)


class ListenFinishIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    listened_ms: int = Field(ge=0, le=4 * 60 * 60 * 1000)


class TranslateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=TRANSLATE_MAX_CHARS)


class TransliterateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=TRANSLITERATE_MAX_CHARS)
    source_language: str = Field(min_length=2, max_length=8)
    target_language: str = Field(min_length=2, max_length=8)


class GenerateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    count: int = Field(default=3, ge=1, le=5)
    mode: str = Field(default="fallback", pattern="^(fallback|draft)$")


def _err(status: int, code: str, message: str, **details) -> ActivityError:
    return ActivityError(status, code, message, **details)


def _sarvam_error(err: Exception) -> ActivityError:
    if isinstance(err, AINotConfiguredError):
        return _err(503, "ai_not_configured", "AI features are not set up on this server.")
    if isinstance(err, SarvamRateLimitedError):
        return _err(429, "rate_limited", err.public_message, retry_after=err.retry_after or 5)
    if isinstance(err, SarvamError):
        return _err(502, "ai_unavailable", err.public_message)
    if isinstance(err, LanguageError):
        return _err(422, err.code, err.message, **err.details)
    raise err


def _hash(*parts: str) -> str:
    return hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()


def register_ai_features(
    app: FastAPI,
    *,
    get_db: Callable[..., Any],
    current_user: Callable[..., Any],
    settings_provider: Callable[[], Settings],
) -> None:
    """Attach the routes. Tests replace the clients on `app.state` with fakes."""
    app.state.tts_client = None
    app.state.translate_client = None
    app.state.transliterate_client = None
    app.state.doc_ai_client = None
    app.state.dubbing_client = None
    app.state.samvaad_client = None
    app.state.stt_client = None
    app.state.limiter_ai_features = RateLimiter(limit=20, window=60)
    sink = getattr(app.state, "usage_recorder", None)
    router = APIRouter()

    def tts() -> SarvamTTSClient:
        if app.state.tts_client is None:
            app.state.tts_client = SarvamTTSClient(settings=settings_provider(), on_usage=sink)
        return app.state.tts_client

    def translator() -> SarvamTranslateClient:
        if app.state.translate_client is None:
            app.state.translate_client = SarvamTranslateClient(settings=settings_provider(), on_usage=sink)
        return app.state.translate_client

    def transliterator() -> SarvamTransliterateClient:
        if app.state.transliterate_client is None:
            app.state.transliterate_client = SarvamTransliterateClient(settings=settings_provider(), on_usage=sink)
        return app.state.transliterate_client

    def doc_ai() -> SarvamDocAIClient:
        if app.state.doc_ai_client is None:
            app.state.doc_ai_client = SarvamDocAIClient(settings=settings_provider(), on_usage=sink)
        return app.state.doc_ai_client

    def dubbing() -> SarvamDubbingClient:
        if app.state.dubbing_client is None:
            app.state.dubbing_client = SarvamDubbingClient(settings=settings_provider(), on_usage=sink)
        return app.state.dubbing_client

    def samvaad() -> SamvaadClient:
        if app.state.samvaad_client is None:
            app.state.samvaad_client = SamvaadClient(settings=settings_provider(), on_usage=sink)
        return app.state.samvaad_client

    def stt() -> SarvamBatchSTTClient:
        if app.state.stt_client is None:
            app.state.stt_client = SarvamBatchSTTClient(settings=settings_provider(), on_usage=sink)
        return app.state.stt_client

    def guard(db: Session, user: User, estimate_inr: float = 0.0) -> None:
        """Bind usage to the user, then apply the per-user rate limit and the daily budget."""
        bind_user(user.id)
        if not app.state.limiter_ai_features.allow(user.id):
            raise _err(429, "rate_limited", "Too many requests. Try again in a minute.", retry_after=60)
        try:
            require_budget(db, user.id, app.state.ai_budget_inr, app.state.clock(), estimate_inr)
        except BudgetExceededError:
            raise _err(429, "ai_budget_exceeded", "Today's AI allowance is used up. Try again tomorrow.") from None

    def cache_root() -> Path:
        return Path(app.state.audio_cache_dir)

    def cached_audio(key: str, make_text: Callable[[], str], language: str, db: Session, user: User) -> dict:
        """Audio chunks for `key`, synthesising and caching them once. Returns the cache metadata."""
        folder = cache_root() / key
        meta_path = folder / "meta.json"
        if meta_path.is_file():
            return json.loads(meta_path.read_text(encoding="utf-8"))
        text = make_text()
        guard(db, user, product_cost_inr("tts", TTS_MODEL, len(text)) or 0.0)
        try:
            result = tts().synthesize(text, language=language)
        except (SarvamError, AINotConfiguredError, LanguageError) as err:
            raise _sarvam_error(err) from None
        folder.mkdir(parents=True, exist_ok=True)
        for i, chunk in enumerate(result.chunks):
            (folder / f"{i}.wav").write_bytes(chunk.audio)
        meta = {"key": key, "chunks": len(result.chunks), "speaker": result.speaker, "model": TTS_MODEL,
                "language": language, "characters": result.characters}
        meta_path.write_text(json.dumps(meta), encoding="utf-8")
        return meta

    # --- usage --------------------------------------------------------------------------------

    @router.get("/api/ai/usage")
    def my_usage(user: User = Depends(current_user), db: Session = Depends(get_db)):
        summary = usage_summary(db, user.id, app.state.clock())
        return {**summary, "budget_inr": app.state.ai_budget_inr}

    # --- listening (Bulbul) -------------------------------------------------------------------

    @router.post("/api/listening-sessions", status_code=201)
    def start_listening(body: ListenIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
        passage = repo.get_passage(db, body.passage_id)
        if passage is None:
            raise _err(404, "passage_not_found", "Passage not found.")
        if passage.language not in SPEAKERS:
            raise _err(422, "tts_language_unsupported", "Listening is not available for this language.")
        speaker = SPEAKERS[passage.language]
        key = _hash("passage", passage.id, passage.language, speaker, TTS_MODEL, _hash(passage.text))
        meta = cached_audio(key, lambda: passage.text, passage.language, db, user)
        row = ListeningSession(user_id=user.id, passage_id=passage.id, speaker=meta["speaker"], pace=body.pace,
                               started_at=app.state.clock())
        db.add(row)
        db.commit()
        return {"id": row.id, "passage_id": passage.id, "language": passage.language, "speaker": meta["speaker"],
                "model": TTS_MODEL, "pace": body.pace, "audio_key": key, "chunks": meta["chunks"]}

    @router.post("/api/listening-sessions/{session_id}/finish")
    def finish_listening(session_id: str, body: ListenFinishIn, user: User = Depends(current_user),
                         db: Session = Depends(get_db)):
        row = db.get(ListeningSession, session_id)
        if row is None or row.user_id != user.id:
            raise _err(404, "session_not_found", "Listening session not found.")
        if row.finished_at is None:
            row.finished_at = app.state.clock()
            row.listened_ms = body.listened_ms
            db.commit()
        return {"id": row.id, "listened_ms": row.listened_ms}

    @router.get("/api/audio/{key}/{index}")
    def audio(key: str, index: int, user: User = Depends(current_user)):
        if len(key) != 64 or any(c not in "0123456789abcdef" for c in key) or not 0 <= index < 100:
            raise _err(404, "audio_not_found", "Audio not found.")
        path = cache_root() / key / f"{index}.wav"
        if not path.is_file():
            raise _err(404, "audio_not_found", "Audio not found.")
        return FileResponse(path, media_type="audio/wav")

    @router.post("/api/activities/{attempt_id}/listen")
    def listen_feedback(attempt_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
        attempt = db.get(ActivityAttempt, attempt_id)
        if attempt is None or attempt.user_id != user.id:
            raise _err(404, "attempt_not_found", "Answer not found.")
        if attempt.evaluation_status != "ok" or not attempt.evaluation:
            raise _err(409, "feedback_not_ready", "There is no feedback to read aloud yet.")
        text = feedback_text(attempt.evaluation)
        if attempt.language not in SPEAKERS:
            raise _err(422, "tts_language_unsupported", "Listening is not available for this language.")
        key = _hash("feedback", user.id, attempt.id, attempt.language, SPEAKERS[attempt.language], _hash(text))
        meta = cached_audio(key, lambda: text, attempt.language, db, user)
        return {"audio_key": key, "chunks": meta["chunks"], "speaker": meta["speaker"], "model": TTS_MODEL}

    # --- translation (Mayura) -----------------------------------------------------------------

    def translate_cached(db: Session, user: User, text: str, source: str, target: str) -> str:
        key = _hash(TRANSLATE_MODEL, source, target, normalize(text))
        hit = db.get(TranslationCache, key)
        if hit is not None:
            return hit.translated_text
        guard(db, user, product_cost_inr("translate", TRANSLATE_MODEL, len(text)) or 0.0)
        try:
            result = translator().translate(text, source=source, target=target)
        except (SarvamError, AINotConfiguredError, LanguageError) as err:
            raise _sarvam_error(err) from None
        except ValueError as err:
            raise _err(422, "translation_invalid", str(err)) from None
        db.add(TranslationCache(key=key, model=TRANSLATE_MODEL, source_language=source, target_language=target,
                                translated_text=result.text, created_at=app.state.clock()))
        db.commit()
        return result.text

    def support_language(db: Session, user: User) -> str:
        return repo.get_settings(db, user.id).support_language or "en"

    def mark_assisted(db: Session, reading: ReadingSession) -> None:
        if not reading.assisted:
            reading.assisted = True
            db.commit()

    @router.post("/api/reading-sessions/{session_id}/translate")
    def translate_sentence(session_id: str, body: TranslateIn, user: User = Depends(current_user),
                           db: Session = Depends(get_db)):
        reading = repo.get_reading_for_user(db, user.id, session_id)
        if reading is None:
            raise _err(404, "session_not_found", "Reading session not found.")
        text = normalize(body.text).strip()
        if not text or text not in normalize(reading.passage.text):
            raise _err(422, "text_not_in_passage", "Select a sentence from the passage to translate.")
        source, target = reading.passage.language, support_language(db, user)
        if source == target:
            raise _err(422, "same_language", "The passage is already in your support language.")
        if target not in API_CODES["translate"] or source not in API_CODES["translate"]:
            raise _err(422, "translate_language_unsupported", "Translation is not available for this language.")
        translated = translate_cached(db, user, text, source, target)
        mark_assisted(db, reading)  # any translation keeps this reading out of baselines
        return {"text": translated, "source_language": source, "target_language": target,
                "model": TRANSLATE_MODEL, "assisted": True}

    @router.post("/api/activities/{attempt_id}/translate-feedback")
    def translate_feedback(attempt_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
        attempt = db.get(ActivityAttempt, attempt_id)
        if attempt is None or attempt.user_id != user.id:
            raise _err(404, "attempt_not_found", "Answer not found.")
        if attempt.evaluation_status != "ok" or not attempt.evaluation:
            raise _err(409, "feedback_not_ready", "There is no feedback to translate yet.")
        source, target = attempt.language, support_language(db, user)
        if source == target:
            raise _err(422, "same_language", "The feedback is already in your support language.")
        parts = feedback_parts(attempt.evaluation)
        out = [translate_cached(db, user, p[:TRANSLATE_MAX_CHARS], source, target) for p in parts]
        reading = db.get(ReadingSession, attempt.reading_session_id)
        if reading is not None:
            mark_assisted(db, reading)
        return {"parts": out, "source_language": source, "target_language": target, "model": TRANSLATE_MODEL}

    # --- oral reading (Saaras batch) ----------------------------------------------------------

    def oral_out(row: OralReading) -> dict:
        return {
            "id": row.id, "passage_id": row.passage_id, "status": row.status, "error": row.error,
            "audio_seconds": row.audio_seconds, "words_total": row.words_total, "words_matched": row.words_matched,
            "words_skipped": row.words_skipped, "words_substituted": row.words_substituted,
            "words_inserted": row.words_inserted, "oral_wpm": row.oral_wpm,
        }

    def run_oral_job(row_id: str, path: str, language: str, passage_text: str, seconds: float, user_id: str) -> None:
        bind_user(user_id)
        factory = app.state.session_factory
        try:
            def remember(job_id: str) -> None:
                with factory() as db:
                    r = db.get(OralReading, row_id)
                    r.job_id = job_id
                    db.commit()

            result = stt().transcribe_file(Path(path), language=language, audio_seconds=seconds, on_job=remember)
            a = align(passage_text, result.transcript)
            values = dict(status="done", words_total=a.total, words_matched=a.matched, words_skipped=a.skipped,
                          words_substituted=a.substituted, words_inserted=a.inserted, oral_wpm=a.oral_wpm(seconds))
        except (SarvamError, AINotConfiguredError, LanguageError, ValueError) as err:
            logger.warning("oral reading failed (%s)", type(err).__name__)
            values = dict(status="failed", error="ai_not_configured" if isinstance(err, AINotConfiguredError)
                          else "transcription_failed")
        finally:
            try:
                os.remove(path)  # audio is never kept
            except OSError:
                pass
        with factory() as db:
            r = db.get(OralReading, row_id)
            for k, v in values.items():
                setattr(r, k, v)
            r.finished_at = app.state.clock()
            db.commit()

    @router.post("/api/passages/{passage_id}/oral-readings", status_code=202)
    async def start_oral(passage_id: str, request: Request, background: BackgroundTasks,
                         user: User = Depends(current_user), db: Session = Depends(get_db)):
        content_type = (request.headers.get("content-type") or "").split(";")[0].strip().lower()
        if content_type not in ORAL_AUDIO_TYPES:
            raise _err(415, "audio_type_unsupported", "This recording format is not supported.")
        try:
            duration_ms = int(request.headers.get("x-audio-duration-ms", ""))
        except ValueError:
            raise _err(422, "duration_missing", "The recording length is missing.") from None
        if not ORAL_MIN_MS <= duration_ms <= ORAL_MAX_MS:
            raise _err(422, "duration_out_of_range", "Recordings must be between 5 seconds and 15 minutes.")
        declared = request.headers.get("content-length")
        if declared and declared.isdigit() and int(declared) > ORAL_MAX_BYTES:
            raise _err(413, "audio_too_large", "The recording is too large.")
        passage = repo.get_passage(db, passage_id)
        if passage is None:
            raise _err(404, "passage_not_found", "Passage not found.")
        if passage.language not in API_CODES["stt_batch"]:
            raise _err(422, "stt_language_unsupported", "Oral reading is not available for this language.")
        seconds = duration_ms / 1000
        await run_in_threadpool(guard, db, user, product_cost_inr("stt_batch", "saaras:v4", seconds) or 0.0)
        audio = await request.body()
        if not audio:
            raise _err(422, "audio_empty", "The recording is empty.")
        if len(audio) > ORAL_MAX_BYTES:
            raise _err(413, "audio_too_large", "The recording is too large.")
        fd, path = tempfile.mkstemp(suffix=ORAL_AUDIO_TYPES[content_type], prefix="oryva-oral-")
        with os.fdopen(fd, "wb") as f:
            f.write(audio)
        row = OralReading(user_id=user.id, passage_id=passage.id, status="processing", audio_seconds=seconds,
                          created_at=app.state.clock())
        db.add(row)
        db.commit()
        background.add_task(run_oral_job, row.id, path, passage.language, passage.text, seconds, user.id)
        return oral_out(row)

    @router.get("/api/oral-readings/{reading_id}")
    def oral_status(reading_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
        row = db.get(OralReading, reading_id)
        if row is None or row.user_id != user.id:
            raise _err(404, "oral_reading_not_found", "Oral reading not found.")
        return oral_out(row)

    # --- AI-drafted questions (Token Factory + Prism) -----------------------------------------

    def question_out(q) -> dict:
        return {"id": q.id, "prompt": q.prompt, "options": q.options, "review_status": q.review_status,
                "model": q.model, "prompt_version": q.prompt_version}

    @router.get("/api/passages/{passage_id}/generated-questions")
    def generated(passage_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
        if repo.get_passage(db, passage_id) is None:
            raise _err(404, "passage_not_found", "Passage not found.")
        return [question_out(q) for q in repo.list_generated_questions(db, passage_id)]

    @router.post("/api/passages/{passage_id}/generated-questions", status_code=201)
    def generate(passage_id: str, body: GenerateIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
        passage: Passage | None = repo.get_passage(db, passage_id)
        if passage is None:
            raise _err(404, "passage_not_found", "Passage not found.")
        guard(db, user, 0.2)  # rough upper estimate for one generation and its Prism check
        pipeline = CheckedQuestionPipeline(app.state.get_chat_client(), app.state.get_decisions_client())
        try:
            result = pipeline.generate(passage.language, passage.text, count=body.count, mode=body.mode)
        except (SarvamError, AINotConfiguredError, LanguageError) as err:
            raise _sarvam_error(err) from None
        rows = repo.save_generated_questions(db, passage.id, result.candidates)
        return {"saved": [question_out(q) for q in rows], "prism_checked": result.prism_checked,
                "used_fallback": result.used_fallback,
                "reports": {m: {"valid": r.valid, "grounded": r.grounded, "prism_passed": r.prism_passed,
                                "kept": r.kept, "error": r.error} for m, r in result.reports.items()}}

    # --- stateless tools: Document AI parse + Transliterate -----------------------------------

    @router.post("/api/tools/doc-parse")
    async def parse_document(request: Request, language: str = "en",
                             user: User = Depends(current_user), db: Session = Depends(get_db)):
        content_type = (request.headers.get("content-type") or "").split(";")[0].strip().lower()
        if content_type not in DOC_TYPES:
            raise _err(415, "doc_type_unsupported", "Upload a PDF, PNG, JPEG or TIFF file.")
        if language not in API_CODES["doc_ai"]:
            raise _err(422, "doc_ai_language_unsupported", "Document AI is not available for this language.")
        declared = request.headers.get("content-length")
        if declared and declared.isdigit() and int(declared) > DOC_MAX_BYTES:
            raise _err(413, "doc_too_large", "The file is larger than 5 MB.")
        await run_in_threadpool(guard, db, user, product_cost_inr("doc_ai", DOC_AI_MODEL, 1) or 0.0)
        raw = await request.body()
        if not raw:
            raise _err(422, "doc_empty", "The uploaded file is empty.")
        if len(raw) > DOC_MAX_BYTES:
            raise _err(413, "doc_too_large", "The file is larger than 5 MB.")
        fd, path = tempfile.mkstemp(suffix=DOC_TYPES[content_type], prefix="oryva-doc-")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(raw)
            result = await run_in_threadpool(
                lambda: doc_ai().parse_file(Path(path), language=language, content_type=content_type),
            )
        except (SarvamError, AINotConfiguredError, LanguageError) as err:
            raise _sarvam_error(err) from None
        finally:
            try:
                os.remove(path)  # uploaded documents are never kept
            except OSError:
                pass
        return {
            "text": result.text,
            "language": language,
            "language_code": result.language_code,
            "pages": result.pages,
            "cost_inr": result.cost_inr,
            "truncated_for_transliterate": len(result.text) > TRANSLITERATE_MAX_CHARS,
        }

    @router.post("/api/tools/transliterate")
    def transliterate_text(body: TransliterateIn, user: User = Depends(current_user),
                           db: Session = Depends(get_db)):
        src, tgt = body.source_language.strip(), body.target_language.strip()
        if src == tgt:
            raise _err(422, "same_language", "Choose two different languages for transliteration.")
        if src not in API_CODES["transliterate"] or tgt not in API_CODES["transliterate"]:
            raise _err(422, "transliterate_language_unsupported", "Transliteration is not available for this language.")
        text = normalize(body.text).strip()
        if not text:
            raise _err(422, "text_empty", "Enter some text to transliterate.")
        if len(text) > TRANSLITERATE_MAX_CHARS:
            raise _err(422, "text_too_long", "Enter 1,000 characters or fewer.")
        guard(db, user, product_cost_inr("transliterate", "transliterate", len(text)) or 0.0)
        try:
            result = transliterator().transliterate(text, source=src, target=tgt)
        except (SarvamError, AINotConfiguredError, LanguageError) as err:
            raise _sarvam_error(err) from None
        except ValueError as err:
            raise _err(422, "transliterate_invalid", str(err)) from None
        return {
            "text": result.text,
            "source_language": src,
            "target_language": tgt,
            "source_code": result.source_code,
            "target_code": result.target_code,
            "characters": result.characters,
            "cost_inr": result.cost_inr,
        }

    # --- Content Studio / Dubbing (stateless job starter & status poll) -----------------------

    @router.post("/api/tools/dub", status_code=202)
    async def start_dub(
        request: Request,
        source: str = "en",
        target: str = "ta",
        exports: str = "video,srt",
        user: User = Depends(current_user),
        db: Session = Depends(get_db),
    ):
        content_type = (request.headers.get("content-type") or "").split(";")[0].strip().lower()
        if content_type not in DUB_TYPES:
            raise _err(415, "dub_type_unsupported", "Upload an MP4, WebM, MP3, WAV or M4A file.")
        src, tgt = source.strip(), target.strip()
        if src == tgt:
            raise _err(422, "same_language", "Choose two different languages for dubbing.")
        dub_codes = API_CODES["dubbing"]
        if src not in dub_codes or tgt not in dub_codes:
            raise _err(422, "dub_language_unsupported", "Dubbing is not available for this language.")
        export_list = [e.strip().lower() for e in exports.split(",") if e.strip()]
        if not export_list or any(e not in DUB_EXPORTS for e in export_list):
            raise _err(422, "dub_exports_invalid", "Exports must be chosen from video, audio, and srt.")
        declared = request.headers.get("content-length")
        if declared and declared.isdigit() and int(declared) > DUB_MAX_BYTES:
            raise _err(413, "dub_too_large", "The file is larger than 25 MB.")
        await run_in_threadpool(guard, db, user, product_cost_inr("dubbing", DUBBING_MODEL, 1.0) or 0.0)
        raw = await request.body()
        if not raw:
            raise _err(422, "dub_empty", "The uploaded file is empty.")
        if len(raw) > DUB_MAX_BYTES:
            raise _err(413, "dub_too_large", "The file is larger than 25 MB.")
        fd, path = tempfile.mkstemp(suffix=DUB_TYPES[content_type], prefix="oryva-dub-")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(raw)
            job = await run_in_threadpool(
                lambda: dubbing().start_file(
                    Path(path),
                    source_language_code=dub_codes[src],
                    target_language_codes=(dub_codes[tgt],),
                    export_options=export_list,
                    content_type=content_type,
                    estimated_minutes=1.0,
                ),
            )
        except (SarvamError, AINotConfiguredError, LanguageError) as err:
            raise _sarvam_error(err) from None
        except ValueError as err:
            raise _err(422, "dub_invalid", str(err)) from None
        finally:
            try:
                os.remove(path)  # uploaded media is never kept
            except OSError:
                pass
        return {
            "job_id": job.job_id,
            "status": "queued",
            "source_language": src,
            "target_language": tgt,
            "source_code": dub_codes[src],
            "target_code": dub_codes[tgt],
            "exports": list(dict.fromkeys(export_list)),
        }

    @router.get("/api/tools/dub/{job_id}")
    def dub_status(job_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
        if not DUB_JOB_ID_RE.match(job_id):
            raise _err(422, "dub_job_invalid", "Invalid dubbing job ID.")
        guard(db, user, 0.0)
        try:
            state, progress = dubbing().get_status(job_id)
            export_items = []
            if state == "completed":
                export_items = [
                    {
                        "export_type": item.export_type,
                        "target_language": item.target_language,
                        "status": item.status,
                        "download_url": item.download_url,
                    }
                    for item in dubbing().get_exports(job_id)
                ]
        except (SarvamError, AINotConfiguredError, LanguageError) as err:
            raise _sarvam_error(err) from None
        return {
            "job_id": job_id,
            "status": state,
            "progress": progress,
            "exports": export_items,
        }

    # --- Sarvam Voice Agent (Samvaad) signed-URL proxy ----------------------------------------
    # Matches `@sarvam/voice-agents-sdk` v0.0.42 `ConversationAgent` with `baseUrl: "/api/sarvam/"`
    # and `apiKey: ""`, so SARVAM_API_KEY never leaves the server.

    def _samvaad_ids() -> tuple[str, str, str]:
        return (
            getattr(app.state, "samvaad_org_id", "") or "",
            getattr(app.state, "samvaad_workspace_id", "") or "",
            getattr(app.state, "samvaad_app_id", "") or "",
        )

    @router.get("/api/sarvam/config")
    def samvaad_config(user: User = Depends(current_user)):
        org_id, workspace_id, app_id = _samvaad_ids()
        ids_present = bool(org_id and workspace_id and app_id)
        key_present = settings_provider().ai_configured
        return {
            "configured": ids_present and key_present,
            "org_id": org_id if ids_present else "",
            "workspace_id": workspace_id if ids_present else "",
            "app_id": app_id if ids_present else "",
            "user_identifier": user.id,
        }

    @router.get("/api/sarvam/orgs/{org_id}/workspaces/{workspace_id}/apps/{app_id}/url")
    def samvaad_signed_url(
        org_id: str,
        workspace_id: str,
        app_id: str,
        interaction_type: str = "call",
        version: int | None = None,
        user: User = Depends(current_user),
        db: Session = Depends(get_db),
    ):
        cfg_org, cfg_ws, cfg_app = _samvaad_ids()
        if not (cfg_org and cfg_ws and cfg_app):
            raise _err(503, "samvaad_not_configured", "Voice agent identifiers are not configured on this server.")
        if (org_id, workspace_id, app_id) != (cfg_org, cfg_ws, cfg_app):
            raise _err(403, "samvaad_app_forbidden", "Requested voice agent does not match server configuration.")
        guard(db, user, 0.0)
        try:
            session = samvaad().get_signed_url(
                org_id=cfg_org,
                workspace_id=cfg_ws,
                app_id=cfg_app,
                interaction_type=interaction_type,
                version=version,
            )
        except (SarvamError, AINotConfiguredError, LanguageError) as err:
            raise _sarvam_error(err) from None
        except ValueError as err:
            raise _err(422, "samvaad_invalid", str(err)) from None
        return {"url": session.url, "reference_id": session.reference_id}

    app.include_router(router)


def feedback_parts(evaluation: dict) -> list[str]:
    """The reader-facing feedback text, in display order: summary, then suggestions."""
    overall = evaluation.get("overall") or {}
    parts = [overall.get("summary") or ""]
    parts += [s if isinstance(s, str) else str(s.get("text", "")) for s in evaluation.get("suggestions") or []]
    return [p for p in (x.strip() for x in parts) if p]


def feedback_text(evaluation: dict) -> str:
    return "\n".join(feedback_parts(evaluation))

