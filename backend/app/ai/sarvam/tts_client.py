"""Bulbul text-to-speech client. `POST /text-to-speech` through `client.text_to_speech.convert`.

Docs (checked 2026-12-27): https://docs.sarvam.ai/api/api-guides-tutorials/models/bulbul.md and
https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/best-practices.md
- Always `model="bulbul:v4-flash"` (the API falls back to bulbul:v3 when model is left out).
- Always an explicit persona `speaker` built for the language; v3 names such as `shubh` are refused.
- At most 2,500 characters per REST request. Text is split at sentence boundaries (., !, ?, danda) so
  intonation is not cut mid-sentence.
- Response JSON `{"request_id", "audios": [base64]}`; WAV at 22050 Hz by default. Decoded here.
- `pace` 0.5 to 2.0. ₹2 per 1,000 characters on Pay as you go. 150 requests/min (we use 120).
Text and audio are never logged.
"""

from __future__ import annotations

import base64
import binascii
import random
import re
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

TTS_MODEL = "bulbul:v4-flash"
MAX_CHARS = 2500
MIN_PACE, MAX_PACE = 0.5, 2.0
DEFAULT_TIMEOUT_SECONDS = 60.0

# One v4-flash persona per language. Names from the sarvamai 0.1.52 speaker list, except Malayalam and Odia,
# whose personas are newer than that SDK and are named in the best-practices page above
# (`sreejith_ml_customer`, `ipsita_or_customer`). Odia speaker IDs use `or`; its language_code is `od-IN`.
SPEAKERS: dict[str, str] = {
    "en": "aparna_en_edtech",  # the docs' EdTech/tutor pick for English
    "hi": "ishita_hi_edtech",
    "bn": "roopa_bn_conversational",
    "ta": "gokul_ta_narration",
    "te": "kavitha_te_narration",
    "kn": "chaitra_kn_narration",
    "ml": "sreejith_ml_customer",
    "mr": "neha_mr_narration",
    "gu": "pooja_gu_conversational",
    "pa": "harpreet_pa_narration",
    "or": "ipsita_or_customer",
}

_SENTENCE_END = re.compile(r"(?<=[.!?\u0964\u0965])\s+")


def split_sentences(text: str, limit: int = MAX_CHARS) -> list[str]:
    """Split at sentence ends into chunks of at most `limit` characters. A single over-long sentence is
    split at the last space before the limit (and hard-cut only if it has no space)."""
    chunks: list[str] = []
    current = ""
    for sentence in (s.strip() for s in _SENTENCE_END.split(text.strip())):
        if not sentence:
            continue
        while len(sentence) > limit:
            cut = sentence.rfind(" ", 0, limit)
            cut = cut if cut > 0 else limit
            if current:
                chunks.append(current)
                current = ""
            chunks.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        if current and len(current) + 1 + len(sentence) > limit:
            chunks.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        chunks.append(current)
    return chunks


@dataclass(frozen=True)
class SpeechChunk:
    text_chars: int
    audio: bytes  # WAV
    request_id: str | None


@dataclass(frozen=True)
class SpeechResult:
    chunks: tuple[SpeechChunk, ...]
    language_code: str
    speaker: str
    pace: float
    characters: int
    cost_inr: float


class SarvamTTSClient:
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
        self._limiter = limiter or family_limiter("tts")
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

    def synthesize(self, text: str, *, language: str, pace: float = 1.0, speaker: str | None = None) -> SpeechResult:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must not be empty")
        if not MIN_PACE <= pace <= MAX_PACE:
            raise ValueError("pace must be from 0.5 to 2.0")
        code = api_code("tts", language)  # raises LanguageError for other languages
        voice = speaker or SPEAKERS[language]
        sdk = self._client()
        chunks: list[SpeechChunk] = []
        total_chars = 0
        for part in split_sentences(text):
            started = self._clock()
            try:
                response, _ = call_with_retry(
                    lambda part=part: sdk.text_to_speech.convert(
                        text=part,
                        language_code=code,
                        model=TTS_MODEL,
                        speaker=voice,
                        pace=pace,
                        request_options={"max_retries": 0, "timeout_in_seconds": int(self._timeout)},
                    ),
                    retry=self._retry,
                    limiter=self._limiter,
                    sleep=self._sleep,
                    random_fn=self._random,
                    label=f"model={TTS_MODEL}",
                )
            except ValidationError:
                emit(self._on_usage, UsageEvent("tts", TTS_MODEL, 0, "chars", 0.0, self._clock() - started,
                                                "invalid_response"))
                raise SarvamResponseError("TTS response has an unexpected shape") from None
            except SarvamError as err:
                emit(self._on_usage, UsageEvent("tts", TTS_MODEL, 0, "chars", 0.0, self._clock() - started,
                                                _status_of(err)))
                raise
            cost = product_cost_inr("tts", TTS_MODEL, len(part)) or 0.0
            audios = getattr(response, "audios", None)
            try:
                audio = b"".join(base64.b64decode(a, validate=True) for a in audios or [])
            except (binascii.Error, TypeError):
                audio = b""
            if not audio:
                emit(self._on_usage, UsageEvent("tts", TTS_MODEL, len(part), "chars", cost, self._clock() - started,
                                                "empty_audio"))
                raise SarvamResponseError("TTS response has no audio")
            emit(self._on_usage, UsageEvent("tts", TTS_MODEL, len(part), "chars", cost, self._clock() - started, "ok"))
            chunks.append(SpeechChunk(len(part), audio, getattr(response, "request_id", None)))
            total_chars += len(part)
        return SpeechResult(
            chunks=tuple(chunks),
            language_code=code,
            speaker=voice,
            pace=pace,
            characters=total_chars,
            cost_inr=product_cost_inr("tts", TTS_MODEL, total_chars) or 0.0,
        )
