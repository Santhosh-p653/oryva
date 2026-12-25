"""Data access. All queries are parameterized through SQLAlchemy."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .models import AuthSession, User, UserSettings, utcnow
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
