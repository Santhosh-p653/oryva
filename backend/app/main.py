"""FastAPI application factory."""

from __future__ import annotations

import logging
from collections.abc import Iterator

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from . import repository as repo
from .config import AppConfig, get_settings, install_log_redaction, load_app_config
from .db import make_engine, make_session_factory
from .models import User
from .schemas import Credentials, LoginRequest, SettingsIn, SettingsOut, UserOut
from .security import RateLimiter, hash_password, new_session_token, verify_password

COOKIE_NAME = "oryva_session"
STATE_CHANGING = {"POST", "PUT", "PATCH", "DELETE"}
logger = logging.getLogger("oryva")


def create_app(config: AppConfig | None = None, engine: Engine | None = None) -> FastAPI:
    config = config or load_app_config()
    engine = engine or make_engine(config.database_url)
    factory = make_session_factory(engine)
    install_log_redaction()

    app = FastAPI(title="Oryva API", version="1.0.0")
    app.state.limiter_login = RateLimiter(limit=10, window=60)
    app.state.limiter_register = RateLimiter(limit=5, window=60)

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
        if not app.state.limiter_register.allow(client_key(request, body.email)):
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

    @app.get("/api/settings", response_model=SettingsOut)
    def read_settings(user: User = Depends(current_user), db: Session = Depends(get_db)):
        return repo.get_settings(db, user.id)

    @app.put("/api/settings", response_model=SettingsOut)
    def write_settings(body: SettingsIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
        return repo.update_settings(db, user.id, body.model_dump())

    @app.post("/api/settings/reset", response_model=SettingsOut)
    def reset(user: User = Depends(current_user), db: Session = Depends(get_db)):
        return repo.reset_settings(db, user.id)

    return app


def get_app() -> FastAPI:
    return create_app()
