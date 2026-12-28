"""FastAPI application factory."""

from __future__ import annotations

import logging
import tempfile
from collections.abc import Iterator

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from . import repository as repo
from .active_learning import register_active_learning
from .ai_features import register_ai_features
from .ai_usage import UsageRecorder
from .analytics_ml import ReadingPoint, analyze_readings
from .config import AppConfig, get_settings, install_log_redaction, load_app_config
from . import quiz as quiz_rules
from .content import PassageIn, QuestionIn, load_passages, load_questions, sync_passages, sync_questions
from .daily_news import DailyNewsCache
from .db import make_engine, make_session_factory
from .models import Baseline, QuizAttempt, ReadingSession, User, utcnow
from .schemas import (
    AnswerReview,
    BaselineOut,
    CalibrationProgress,
    Credentials,
    DeleteAccountIn,
    FinishReadingIn,
    Language,
    LoginRequest,
    PassageDetail,
    PassageSummary,
    QuestionOut,
    QuizIn,
    QuizResultOut,
    ReadingOut,
    SettingsIn,
    SettingsOut,
    StartReadingIn,
    UserOut,
)
from .security import RateLimiter, hash_password, new_session_token, verify_password
from .text_metrics import words, words_per_minute

COOKIE_NAME = "oryva_session"
# Allows for clock skew and network delay between the browser timer and the server.
ACTIVE_TIME_TOLERANCE_MS = 2_000
STATE_CHANGING = {"POST", "PUT", "PATCH", "DELETE"}
logger = logging.getLogger("oryva")


def create_app(
    config: AppConfig | None = None,
    engine: Engine | None = None,
    passages: list[PassageIn] | None = None,
    questions: list[QuestionIn] | None = None,
) -> FastAPI:
    config = config or load_app_config()
    engine = engine or make_engine(config.database_url)
    factory = make_session_factory(engine)
    install_log_redaction()

    # Curated content is synced into the database on startup. Run `alembic upgrade head` first.
    passages = load_passages() if passages is None else passages
    if questions is None:
        questions = load_questions(passage_ids={p.id for p in passages})
    with factory() as db:
        sync_passages(db, passages)
        sync_questions(db, questions)

    app = FastAPI(title="Oryva API", version="1.2.0")
    app.state.clock = utcnow  # replaced in tests
    app.state.limiter_login = RateLimiter(limit=10, window=60)
    app.state.limiter_register = RateLimiter(limit=5, window=60)
    # Every Sarvam call is written to ai_usage; each user has a daily rupee budget (ADR-008).
    app.state.usage_recorder = UsageRecorder(factory, clock=lambda: app.state.clock())
    app.state.ai_budget_inr = config.ai_daily_budget_inr
    # Tests pass no cache dir, so audio goes to a fresh temporary folder instead of the repo.
    app.state.audio_cache_dir = config.audio_cache_dir or tempfile.mkdtemp(prefix="oryva-audio-")
    app.state.samvaad_org_id = config.samvaad_org_id
    app.state.samvaad_workspace_id = config.samvaad_workspace_id
    app.state.samvaad_app_id = config.samvaad_app_id
    app.state.session_factory = factory
    app.state.news_cache = DailyNewsCache()
    app.state.news_http_get = None

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(config.allowed_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Content-Type"],
    )

    @app.middleware("http")
    async def origin_check(request: Request, call_next):
        # CSRF defence: state-changing requests must come from an allowed Origin.
        if request.method in STATE_CHANGING:
            origin = request.headers.get("origin")
            if origin not in config.allowed_origins:
                return JSONResponse({"detail": "Origin not allowed."}, status_code=403)
        return await call_next(request)

    def get_db() -> Iterator[Session]:
        db = factory()
        try:
            yield db
        finally:
            db.close()

    def current_user(request: Request, db: Session = Depends(get_db)) -> User:
        token = request.cookies.get(COOKIE_NAME)
        user = repo.get_user_for_token(db, token) if token else None
        if user is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not signed in.")
        return user

    def start_session(response: Response, db: Session, user: User) -> None:
        token = new_session_token()
        repo.create_session(db, user.id, token, config.session_days)
        response.set_cookie(
            COOKIE_NAME,
            token,
            max_age=config.session_days * 86400,
            httponly=True,
            samesite="lax",
            secure=config.cookie_secure,
            path="/",
        )

    def client_key(request: Request, email: str) -> str:
        host = request.client.host if request.client else "unknown"
        return f"{host}|{email}"

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "ai_configured": get_settings().ai_configured}

    @app.post("/api/auth/register", response_model=UserOut, status_code=201)
    def register(body: Credentials, request: Request, response: Response, db: Session = Depends(get_db)):
        # Limit account creation per client, not per email, or each new email gets a fresh allowance.
        if not app.state.limiter_register.allow(client_key(request, "register")):
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts. Try again soon.")
        try:
            user = repo.create_user(db, body.email, hash_password(body.password))
        except repo.EmailTakenError:
            raise HTTPException(status.HTTP_409_CONFLICT, "Unable to register with these details.")
        start_session(response, db, user)
        return UserOut(id=user.id, email=user.email)

    @app.post("/api/auth/login", response_model=UserOut)
    def login(body: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
        email = body.email.strip().lower()
        if not app.state.limiter_login.allow(client_key(request, email)):
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts. Try again soon.")
        user = repo.get_user_by_email(db, email)
        if not verify_password(user.password_hash if user else None, body.password) or user is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password.")
        start_session(response, db, user)
        return UserOut(id=user.id, email=user.email)

    @app.post("/api/auth/logout", status_code=204)
    def logout(request: Request, response: Response, db: Session = Depends(get_db)):
        token = request.cookies.get(COOKIE_NAME)
        if token:
            repo.delete_session(db, token)
        response.delete_cookie(COOKIE_NAME, path="/")
        response.status_code = 204
        return response

    @app.get("/api/auth/me", response_model=UserOut)
    def me(user: User = Depends(current_user)):
        return UserOut(id=user.id, email=user.email)

    @app.delete("/api/auth/me", status_code=204)
    def delete_account(
        body: DeleteAccountIn,
        response: Response,
        user: User = Depends(current_user),
        db: Session = Depends(get_db),
    ):
        if not verify_password(user.password_hash, body.password):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect password.")
        repo.delete_user(db, user.id)
        response.delete_cookie(COOKIE_NAME, path="/")
        response.status_code = 204
        return response

    @app.get("/api/settings", response_model=SettingsOut)
    def read_settings(user: User = Depends(current_user), db: Session = Depends(get_db)):
        return repo.get_settings(db, user.id)

    @app.put("/api/settings", response_model=SettingsOut)
    def write_settings(body: SettingsIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
        return repo.update_settings(db, user.id, body.model_dump())

    @app.post("/api/settings/reset", response_model=SettingsOut)
    def reset(user: User = Depends(current_user), db: Session = Depends(get_db)):
        return repo.reset_settings(db, user.id)

    # --- reading (Phase 2) ---------------------------------------------------------------

    def reading_out(row: ReadingSession) -> ReadingOut:
        return ReadingOut(
            id=row.id,
            passage_id=row.passage_id,
            passage_title=row.passage.title,
            language=row.passage.language,
            mode=row.mode,
            purpose=row.purpose,
            started_at=repo.as_utc(row.started_at),
            finished_at=repo.as_utc(row.finished_at) if row.finished_at else None,
            active_ms=row.active_ms,
            words_read=row.words_read,
            word_count=row.passage.word_count,
            wpm=row.wpm,
            # Paragraph mode cannot see which words were read, so its WPM is an estimate (ADR-002).
            wpm_is_estimate=row.mode == "paragraph",
            assisted=bool(row.assisted),
        )

    @app.get("/api/passages", response_model=list[PassageSummary])
    def list_passages_route(
        language: Language | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)
    ):
        return repo.list_passages(db, language)

    @app.get("/api/passages/{passage_id}", response_model=PassageDetail)
    def passage(passage_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
        row = repo.get_passage(db, passage_id)
        if row is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Passage not found.")
        return PassageDetail(
            **PassageSummary.model_validate(row).model_dump(),
            text=row.text,
            words=words(row.text),
            letter_count=row.letter_count,
            source_title=row.source_title,
            source_author=row.source_author,
            source_url=row.source_url,
            license=row.license,
        )

    @app.post("/api/reading-sessions", response_model=ReadingOut, status_code=201)
    def start_reading(body: StartReadingIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
        if repo.get_passage(db, body.passage_id) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Passage not found.")
        if body.purpose == "calibration":
            # RSVP speed is set by the reader, so only paragraph mode measures a natural pace (ADR-005).
            if body.mode != "paragraph":
                raise HTTPException(422, "Calibration uses paragraph mode.")
            if not repo.list_questions(db, body.passage_id):
                raise HTTPException(422, "This passage has no questions, so it cannot be used for calibration.")
        row = repo.start_reading(db, user.id, body.passage_id, body.mode, app.state.clock(), body.purpose)
        return reading_out(row)

    @app.post("/api/reading-sessions/{session_id}/finish", response_model=ReadingOut)
    def finish_reading(
        session_id: str, body: FinishReadingIn, user: User = Depends(current_user), db: Session = Depends(get_db)
    ):
        row = repo.get_reading_for_user(db, user.id, session_id)
        if row is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Reading session not found.")
        if row.finished_at is not None:
            raise HTTPException(status.HTTP_409_CONFLICT, "This reading session is already finished.")

        total = row.passage.word_count
        if row.mode == "paragraph":
            if body.words_read not in (None, total):
                raise HTTPException(422, "Paragraph mode counts the whole passage; omit words_read.")
            words_read = total
        else:
            if body.words_read is None:
                raise HTTPException(422, "RSVP mode needs words_read.")
            if body.words_read > total:
                raise HTTPException(422, "words_read is larger than the passage.")
            words_read = body.words_read

        now = app.state.clock()
        elapsed_ms = (now - repo.as_utc(row.started_at)).total_seconds() * 1000
        if body.active_ms > elapsed_ms + ACTIVE_TIME_TOLERANCE_MS:
            raise HTTPException(422, "Active time is longer than the time since the session started.")

        wpm = round(words_per_minute(words_read, body.active_ms), 1)
        return reading_out(repo.finish_reading(db, row, now, body.active_ms, words_read, wpm))

    @app.get("/api/reading-sessions", response_model=list[ReadingOut])
    def reading_history(user: User = Depends(current_user), db: Session = Depends(get_db)):
        return [reading_out(row) for row in repo.reading_history(db, user.id)]

    # --- daily newspaper (today/yesterday RSS) & lightweight ML analytics ---------------

    @app.get("/api/news/daily")
    def daily_news(section: str | None = None):
        """Return today and yesterday's public RSS headlines with extracted vocabulary."""
        return app.state.news_cache.get(section=section, http_get=app.state.news_http_get)

    @app.get("/api/analytics/insights")
    def analytics_insights(
        language: Language | None = None,
        user: User = Depends(current_user),
        db: Session = Depends(get_db),
    ):
        """Compute EMA, OLS regression trend, outlier flags, and pace recommendation (stdlib ML)."""
        rows = [
            r
            for r in repo.reading_history(db, user.id)
            if r.finished_at is not None and r.wpm is not None and (language is None or r.passage.language == language)
        ]
        rows.sort(key=lambda r: repo.as_utc(r.finished_at))
        from sqlalchemy import select

        attempts_by_session = {
            a.reading_session_id: a
            for a in db.scalars(
                select(QuizAttempt).where(QuizAttempt.user_id == user.id, QuizAttempt.kind == "immediate")
            )
        }
        points: list[ReadingPoint] = []
        for r in rows:
            attempt = attempts_by_session.get(r.id)
            points.append(
                ReadingPoint(
                    id=r.id,
                    title=r.passage.title,
                    language=r.passage.language,
                    finished_at=repo.as_utc(r.finished_at).isoformat(),
                    wpm=float(r.wpm),
                    active_ms=int(r.active_ms or 0),
                    words_read=int(r.words_read or 0),
                    accuracy=float(attempt.accuracy) if attempt is not None else None,
                    effective_wpm=float(attempt.effective_wpm) if attempt is not None else None,
                )
            )
        return analyze_readings(points)

    # --- quizzes and baselines (Phase 3) -------------------------------------------------

    def baseline_out(row: Baseline | None) -> BaselineOut | None:
        if row is None:
            return None
        out = BaselineOut.model_validate(row)
        return out.model_copy(update={"calibrated_at": repo.as_utc(row.calibrated_at)})

    def calibration_progress(db: Session, user_id: str, language: str) -> CalibrationProgress:
        attempts = repo.calibration_attempts(db, user_id, language)
        results = [
            quiz_rules.CalibrationResult(
                passage_id=a.reading_session.passage_id,
                wpm=a.reading_session.wpm or 0.0,
                accuracy=a.accuracy,
                effective_wpm=a.effective_wpm,
                at=repo.as_utc(a.created_at),
            )
            for a in attempts
        ]
        latest = quiz_rules.latest_per_passage(results)
        done_ids = {r.passage_id for r in latest}
        candidates = repo.passage_ids_with_questions(db, language)
        # Next: a passage never calibrated, otherwise the one calibrated longest ago.
        fresh = [pid for pid in candidates if pid not in done_ids]
        if fresh:
            next_id = fresh[0]
        else:
            oldest = sorted((r for r in latest if r.passage_id in candidates), key=lambda r: r.at)
            next_id = oldest[0].passage_id if oldest else None
        return CalibrationProgress(
            language=language,
            needed=quiz_rules.CALIBRATION_PASSAGES,
            done=min(len(done_ids), quiz_rules.CALIBRATION_PASSAGES),
            next_passage_id=next_id,
            baseline=baseline_out(repo.get_baseline(db, user_id, language)),
        )

    @app.get("/api/passages/{passage_id}/questions", response_model=list[QuestionOut])
    def passage_questions(passage_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
        if repo.get_passage(db, passage_id) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Passage not found.")
        return [
            QuestionOut(id=q.id, prompt=q.prompt, options=q.options, review_status=q.review_status)
            for q in repo.list_questions(db, passage_id)
        ]

    @app.post("/api/reading-sessions/{session_id}/quiz", response_model=QuizResultOut, status_code=201)
    def submit_quiz(
        session_id: str, body: QuizIn, user: User = Depends(current_user), db: Session = Depends(get_db)
    ):
        row = repo.get_reading_for_user(db, user.id, session_id)
        if row is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Reading session not found.")
        if row.finished_at is None or row.wpm is None:
            raise HTTPException(status.HTTP_409_CONFLICT, "Finish reading before answering the questions.")
        if repo.get_quiz(db, row.id) is not None:
            raise HTTPException(status.HTTP_409_CONFLICT, "The questions for this reading are already answered.")

        questions = repo.list_questions(db, row.passage_id)
        if not questions:
            raise HTTPException(422, "This passage has no questions.")
        keys = [quiz_rules.QuestionKey(q.id, q.answer_index, len(q.options)) for q in questions]
        try:
            reviews = quiz_rules.score(keys, body.answers)
        except quiz_rules.AnswerError as exc:
            raise HTTPException(422, str(exc)) from exc

        acc = quiz_rules.accuracy(reviews)
        eff = quiz_rules.effective_wpm(row.wpm, acc)
        now = app.state.clock()
        try:
            repo.create_quiz(
                db,
                user_id=user.id,
                reading_session_id=row.id,
                kind="immediate",
                answers=dict(body.answers),
                correct=sum(r.correct for r in reviews),
                total=len(reviews),
                accuracy=round(acc, 4),
                effective_wpm=eff,
                created_at=now,
            )
        except repo.QuizExistsError:
            raise HTTPException(status.HTTP_409_CONFLICT, "The questions for this reading are already answered.")

        language = row.passage.language
        calibration = None
        if row.purpose == "calibration":
            attempts = repo.calibration_attempts(db, user.id, language)
            values = quiz_rules.compute_baseline(
                quiz_rules.CalibrationResult(
                    passage_id=a.reading_session.passage_id,
                    wpm=a.reading_session.wpm or 0.0,
                    accuracy=a.accuracy,
                    effective_wpm=a.effective_wpm,
                    at=repo.as_utc(a.created_at),
                )
                for a in attempts
            )
            if values is not None:
                repo.save_baseline(db, user.id, language, now, **values.__dict__)
            calibration = calibration_progress(db, user.id, language)

        baseline = repo.get_baseline(db, user.id, language)
        change = None
        if baseline is not None and row.purpose == "practice" and row.mode == "paragraph" and not row.assisted:
            change = quiz_rules.change_percent(eff, baseline.effective_wpm)

        return QuizResultOut(
            reading_session_id=row.id,
            purpose=row.purpose,
            mode=row.mode,
            language=language,
            correct=sum(r.correct for r in reviews),
            total=len(reviews),
            accuracy=round(acc, 4),
            wpm=row.wpm,
            wpm_is_estimate=row.mode == "paragraph",
            effective_wpm=eff,
            review=[
                AnswerReview(
                    question_id=r.question_id, chosen_index=r.chosen_index, answer_index=r.answer_index, correct=r.correct
                )
                for r in reviews
            ],
            baseline=baseline_out(baseline),
            change_vs_baseline_percent=change,
            calibration=calibration,
            assisted=bool(row.assisted),
        )

    # --- active learning (Phase 5, ADR-007) ---------------------------------------------
    # The lambda reads get_settings at call time, so the key is loaded only when an AI feature is used.
    register_active_learning(app, get_db=get_db, current_user=current_user, settings_provider=lambda: get_settings())
    # Listening, oral reading, translation, AI-drafted questions and usage (ADR-008).
    register_ai_features(app, get_db=get_db, current_user=current_user, settings_provider=lambda: get_settings())

    @app.get("/api/baselines", response_model=list[BaselineOut])
    def baselines(user: User = Depends(current_user), db: Session = Depends(get_db)):
        return [baseline_out(b) for b in repo.list_baselines(db, user.id)]

    @app.get("/api/calibration/{language}", response_model=CalibrationProgress)
    def calibration(language: Language, user: User = Depends(current_user), db: Session = Depends(get_db)):
        return calibration_progress(db, user.id, language)

    return app


def get_app() -> FastAPI:
    return create_app()
