"""Single place that reads configuration, including SARVAM_API_KEY.

The key is held in SecretStr, which prints "***" everywhere except through reveal().
The app starts without the key; only AI features raise AINotConfiguredError.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

ENV_VAR_NAME = "SARVAM_API_KEY"
PLACEHOLDER_VALUE = "your_sarvam_api_key_here"
REDACTED = "***"


class AINotConfiguredError(RuntimeError):
    """Raised when an AI feature is used without a key. Never contains a key value."""


class SecretStr:
    """Holds a secret. repr, str and format output are always '***'."""

    __slots__ = ("_value",)

    def __init__(self, value: str) -> None:
        self._value = value

    def reveal(self) -> str:
        return self._value

    def __repr__(self) -> str:
        return REDACTED

    def __str__(self) -> str:
        return REDACTED

    def __format__(self, spec: str) -> str:
        return REDACTED

    def __eq__(self, other: object) -> bool:
        return isinstance(other, SecretStr) and self._value == other._value

    def __hash__(self) -> int:
        return hash(REDACTED)

    def __reduce__(self):
        raise TypeError("SecretStr cannot be pickled")


@dataclass(frozen=True)
class Settings:
    sarvam_api_key: SecretStr | None

    @property
    def ai_configured(self) -> bool:
        return self.sarvam_api_key is not None

    def require_sarvam_api_key(self) -> SecretStr:
        if self.sarvam_api_key is None:
            raise AINotConfiguredError(
                f"{ENV_VAR_NAME} is not configured. "
                "Set it in the root .env file or the environment."
            )
        return self.sarvam_api_key


def project_root() -> Path:
    # backend/app/config.py -> repo root is parents[2]
    return Path(__file__).resolve().parents[2]


def normalize_key(raw: str | None) -> str | None:
    if raw is None:
        return None
    value = raw.strip()
    if not value or value == PLACEHOLDER_VALUE:
        return None
    return value


def load_settings(env_file: Path | None = None) -> Settings:
    path = env_file if env_file is not None else project_root() / ".env"
    if path.is_file():
        load_dotenv(path, override=False)  # real environment variables win
    key = normalize_key(os.environ.get(ENV_VAR_NAME))
    return Settings(sarvam_api_key=SecretStr(key) if key else None)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return load_settings()


class RedactingFilter(logging.Filter):
    """Replaces the secret with '***' in log messages and arguments."""

    def __init__(self, secret: str | None = None) -> None:
        super().__init__()
        self._secret = secret

    def _current_secret(self) -> str | None:
        if self._secret:
            return self._secret
        key = get_settings().sarvam_api_key
        return key.reveal() if key else None

    def filter(self, record: logging.LogRecord) -> bool:
        secret = self._current_secret()
        if secret:
            message = record.getMessage()
            if secret in message:
                record.msg = message.replace(secret, REDACTED)
                record.args = None
        return True


def install_log_redaction(secret: str | None = None) -> None:
    """Attach the redaction filter to the root logger and its handlers."""
    root = logging.getLogger()
    redactor = RedactingFilter(secret)
    root.addFilter(redactor)
    for handler in root.handlers:
        handler.addFilter(redactor)


@dataclass(frozen=True)
class AppConfig:
    database_url: str
    allowed_origins: tuple[str, ...]
    cookie_secure: bool
    session_days: int
    # Per-user spending cap for all Sarvam products together, per UTC day, in rupees (ADR-008).
    ai_daily_budget_inr: float = 5.0
    # Where text-to-speech audio is cached. Git-ignored.
    audio_cache_dir: str = ""
    # Non-secret Sarvam Voice Agent (Samvaad) identifiers for the server-side signed-URL proxy.
    samvaad_org_id: str = ""
    samvaad_workspace_id: str = ""
    samvaad_app_id: str = ""

    @property
    def samvaad_configured(self) -> bool:
        return bool(self.samvaad_org_id and self.samvaad_workspace_id and self.samvaad_app_id)


def load_app_config() -> AppConfig:
    # Load root .env once (env vars always win) so non-secret Samvaad IDs are available too.
    env_path = project_root() / ".env"
    if env_path.is_file():
        load_dotenv(env_path, override=False)
    default_db = f"sqlite:///{(project_root() / 'backend' / 'oryva.db').as_posix()}"
    origins = os.environ.get("ORYVA_ALLOWED_ORIGINS", "http://localhost:3000")
    return AppConfig(
        database_url=os.environ.get("ORYVA_DATABASE_URL", default_db),
        allowed_origins=tuple(o.strip() for o in origins.split(",") if o.strip()),
        cookie_secure=os.environ.get("ORYVA_COOKIE_SECURE", "false").lower() == "true",
        session_days=int(os.environ.get("ORYVA_SESSION_DAYS", "14")),
        ai_daily_budget_inr=float(os.environ.get("ORYVA_AI_DAILY_BUDGET_INR", "5")),
        audio_cache_dir=os.environ.get(
            "ORYVA_AUDIO_CACHE_DIR", (project_root() / "backend" / "data" / "audio_cache").as_posix()
        ),
        samvaad_org_id=os.environ.get("SARVAM_ORG_ID", "").strip(),
        samvaad_workspace_id=os.environ.get("SARVAM_WORKSPACE_ID", "").strip(),
        samvaad_app_id=os.environ.get("SARVAM_APP_ID", "").strip(),
    )
