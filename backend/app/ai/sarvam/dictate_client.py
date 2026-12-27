"""Dictate client: turns a short audio clip into text. `POST /v2/dictate` through `client.dictate.transcribe`.

Settings chosen for this app (see ADR-007):
- `language_code` is always given, never `auto`.
- `style.preset = "none"`, so Dictate does not tidy the reader's words. The reader's own wording, including
  slips, is what the comprehension evaluation needs. Both `text` and the raw `transcript` are returned.
- No vocabulary, context or output_rules.

Reuses the chat client's retry, limiter and error mapping. Audio, transcripts and the key are never logged.
Price: INR 0.50 per audio minute on Pay as you go (ADR-001). Failed and degraded clips are not billed.
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from app.config import Settings, get_settings
from app.languages.dictate import DICTATE_CODES

from .client import RetryPolicy, call_with_retry
from .errors import SarvamError, SarvamResponseError
from .limiter import CallRateLimiter
from .usage import UsageEvent, UsageSink, emit

MAX_AUDIO_BYTES = 10_000_000  # Sarvam limit for a clip
MAX_CLIP_SECONDS = 30
DEFAULT_TIMEOUT_SECONDS = 60.0  # uploads may take a while; Sarvam's own cap is 120 s
# Sarvam: Dictate shares speech-to-text limits (150/min on Pay as you go). Stay under it.
DEFAULT_MAX_CALLS = 120
DEFAULT_PERIOD_SECONDS = 60.0
PRICE_PER_MINUTE_INR = 0.5

_EXTENSIONS = {
    "audio/webm": "clip.webm",
    "audio/ogg": "clip.ogg",
    "audio/wav": "clip.wav",
    "audio/x-wav": "clip.wav",
    "audio/mpeg": "clip.mp3",
    "audio/mp4": "clip.m4a",
    "audio/aac": "clip.aac",
    "audio/flac": "clip.flac",
}
ALLOWED_AUDIO_TYPES = frozenset(_EXTENSIONS)


@dataclass(frozen=True)
class DictateResult:
    text: str  # Dictate's finished text. With style "none" this stays close to the transcript
    transcript: str  # what speech recognition heard, unchanged
    degraded: str | None  # reason the finishing step did not run, else None
    language_code: str | None
    audio_seconds: float
    request_id: str | None
    model: str | None
    cost_inr: float  # 0 for a degraded clip: Sarvam does not bill it


class SarvamDictateClient:
    def __init__(
        self,
        *,
        settings: Settings | None = None,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        retry: RetryPolicy | None = None,
        limiter: CallRateLimiter | None = None,
        sdk: Any = None,
        sleep: Callable[[float], None] = time.sleep,
        random_fn: Callable[[], float] = random.random,
        on_usage: UsageSink | None = None,
    ) -> None:
        self._settings = settings
        self._on_usage = on_usage
        self._timeout = timeout_seconds
        self._retry = retry or RetryPolicy()
        self._limiter = limiter or CallRateLimiter(DEFAULT_MAX_CALLS, DEFAULT_PERIOD_SECONDS)
        self._sdk = sdk
        self._sleep = sleep
        self._random = random_fn
        self.audio_seconds_total = 0.0
        self.cost_total_inr = 0.0

    def _client(self) -> Any:
        if self._sdk is None:
            from sarvamai import SarvamAI

            settings = self._settings or get_settings()
            key = settings.require_sarvam_api_key().reveal()
            self._sdk = SarvamAI(api_subscription_key=key, timeout=self._timeout)
        return self._sdk

    def transcribe(self, audio: bytes, *, content_type: str, language_code: str) -> DictateResult:
        if not isinstance(audio, (bytes, bytearray)) or not audio:
            raise ValueError("audio must not be empty")
        if len(audio) > MAX_AUDIO_BYTES:
            raise ValueError("audio is larger than the Dictate limit")
        if content_type not in ALLOWED_AUDIO_TYPES:
            raise ValueError("unsupported audio type")
        if language_code not in DICTATE_CODES.values():
            raise ValueError("unsupported Dictate language code")

        sdk = self._client()  # raises AINotConfiguredError when there is no key
        file = (_EXTENSIONS[content_type], bytes(audio), content_type)
        try:
            response, _ = call_with_retry(
                lambda: sdk.dictate.transcribe(
                    file=file,
                    language_code=language_code,
                    style={"preset": "none"},
                    # Our retry loop owns retries, so the SDK must not retry as well.
                    request_options={"max_retries": 0, "timeout_in_seconds": int(self._timeout)},
                ),
                retry=self._retry,
                limiter=self._limiter,
                sleep=self._sleep,
                random_fn=self._random,
                label="route=dictate",
            )
        except ValidationError:
            # The SDK could not parse the reply. Its message may quote the body, so it is not passed on.
            emit(self._on_usage, UsageEvent("dictate", "dictate", 0, "seconds", 0.0, 0.0, "invalid_response"))
            raise SarvamResponseError("Dictate response has an unexpected shape") from None
        except SarvamError as err:
            emit(self._on_usage, UsageEvent("dictate", "dictate", 0, "seconds", 0.0, 0.0,
                                            f"http_{err.status_code}" if err.status_code else type(err).__name__))
            raise
        result = self._finish(response)
        emit(self._on_usage, UsageEvent("dictate", result.model or "dictate", result.audio_seconds, "seconds",
                                        result.cost_inr, 0.0, "degraded" if result.degraded else "ok"))
        return result

    def _finish(self, response: Any) -> DictateResult:
        text = getattr(response, "text", None)
        transcript = getattr(response, "transcript", None)
        if not isinstance(text, str) or not isinstance(transcript, str):
            raise SarvamResponseError("Dictate response has no text or transcript")
        degraded = getattr(response, "degraded", None)
        degraded = str(getattr(degraded, "value", degraded)) if degraded else None
        usage = getattr(response, "usage", None)
        seconds = float(getattr(usage, "audio_duration_s", 0.0) or 0.0)
        cost = 0.0 if degraded else seconds / 60 * PRICE_PER_MINUTE_INR
        self.audio_seconds_total += seconds
        self.cost_total_inr += cost
        return DictateResult(
            text=text,
            transcript=transcript,
            degraded=degraded,
            language_code=getattr(response, "language_code", None),
            audio_seconds=seconds,
            request_id=getattr(response, "request_id", None),
            model=getattr(response, "model", None),
            cost_inr=cost,
        )
