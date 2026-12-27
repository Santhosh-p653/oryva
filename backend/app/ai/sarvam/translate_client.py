"""Mayura translation client. `POST /translate` through `client.text.translate`.

Docs (checked 2026-12-27): https://docs.sarvam.ai/api/api-guides-tutorials/models/mayura.md
- Always `model="mayura:v1"`. At most 1,000 characters per request; longer text is refused here rather
  than split, because Oryva translates one selected sentence or one feedback block at a time.
- 11 languages, codes from `app.languages.codes` (Odia `od-IN`). The source is the passage's language,
  never `auto`.
- `mode="formal"`. ₹2 per 1,000 characters on Pay as you go. 60 requests/min (we use 50).
Text is never logged.
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from app.config import Settings, get_settings
from app.languages.codes import api_code

from .client import RetryPolicy, _status_of, call_with_retry
from .errors import SarvamError, SarvamResponseError
from .limiter import CallRateLimiter, family_limiter
from .usage import UsageEvent, UsageSink, emit, product_cost_inr

TRANSLATE_MODEL = "mayura:v1"
MAX_CHARS = 1000
DEFAULT_TIMEOUT_SECONDS = 30.0


@dataclass(frozen=True)
class Translation:
    text: str
    source_code: str
    target_code: str
    characters: int
    cost_inr: float
    request_id: str | None


class SarvamTranslateClient:
    def __init__(
        self,
        *,
        settings: Settings | None = None,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        retry: RetryPolicy | None = None,
        limiter: CallRateLimiter | None = None,
        sdk: Any = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        random_fn: Callable[[], float] = random.random,
        on_usage: UsageSink | None = None,
    ) -> None:
        self._settings = settings
        self._timeout = timeout_seconds
        self._retry = retry or RetryPolicy()
        self._limiter = limiter or family_limiter("translate")
        self._sdk = sdk
        self._sleep = sleep
        self._clock = clock
        self._random = random_fn
        self._on_usage = on_usage

    def _client(self) -> Any:
        if self._sdk is None:
            from sarvamai import SarvamAI

            key = (self._settings or get_settings()).require_sarvam_api_key().reveal()
            self._sdk = SarvamAI(api_subscription_key=key, timeout=self._timeout)
        return self._sdk

    def translate(self, text: str, *, source: str, target: str) -> Translation:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must not be empty")
        if len(text) > MAX_CHARS:
            raise ValueError("text is longer than 1,000 characters")
        if source == target:
            raise ValueError("source and target are the same language")
        src, tgt = api_code("translate", source), api_code("translate", target)
        sdk = self._client()
        started = self._clock()
        try:
            response, _ = call_with_retry(
                lambda: sdk.text.translate(
                    input=text,
                    source_language_code=src,
                    target_language_code=tgt,
                    model=TRANSLATE_MODEL,
                    mode="formal",
                    request_options={"max_retries": 0, "timeout_in_seconds": int(self._timeout)},
                ),
                retry=self._retry,
                limiter=self._limiter,
                sleep=self._sleep,
                random_fn=self._random,
                label=f"model={TRANSLATE_MODEL}",
            )
        except ValidationError:
            emit(self._on_usage, UsageEvent("translate", TRANSLATE_MODEL, 0, "chars", 0.0, self._clock() - started,
                                            "invalid_response"))
            raise SarvamResponseError("Translate response has an unexpected shape") from None
        except SarvamError as err:
            emit(self._on_usage, UsageEvent("translate", TRANSLATE_MODEL, 0, "chars", 0.0, self._clock() - started,
                                            _status_of(err)))
            raise
        cost = product_cost_inr("translate", TRANSLATE_MODEL, len(text)) or 0.0
        out = getattr(response, "translated_text", None)
        if not isinstance(out, str) or not out.strip():
            emit(self._on_usage, UsageEvent("translate", TRANSLATE_MODEL, len(text), "chars", cost,
                                            self._clock() - started, "empty_text"))
            raise SarvamResponseError("Translate response has no text")
        emit(self._on_usage, UsageEvent("translate", TRANSLATE_MODEL, len(text), "chars", cost,
                                        self._clock() - started, "ok"))
        return Translation(out, src, tgt, len(text), cost, getattr(response, "request_id", None))
