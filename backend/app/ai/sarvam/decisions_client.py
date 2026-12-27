"""Sarvam Prism client: calibrated yes/no answers. `POST /v2/systemone` through `client.decisions.create`.

Docs (checked 2026-12-27): https://docs.sarvam.ai/api/token-factory/decisions-api.md and
https://docs.sarvam.ai/api/token-factory/models/sarvam-prism.md
- Always `model="sarvam-prism"`. Body: `state` (string) and `questions` (id -> {type, instructions, criteria}).
- Only `noul` (yes/no) questions are used here. The answer's `noul` is the probability of yes.
- No generation fields (`temperature`, `max_tokens`) are sent: Prism refuses them with 422.
- ₹4 per 1M input tokens, output always 0. 60 s per request. 120 requests/min on Pay as you go.
- Probabilities are calibrated. In Indian languages fewer answers reach 0.9 (about 38% against 68% in
  English), so a 0.9 threshold drops more Indic items. That is expected, not a bug.

Shares retry, error mapping and the usage sink with the other clients. State text is never logged.
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from app.config import Settings, get_settings

from .client import RetryPolicy, _status_of, call_with_retry
from .errors import SarvamError, SarvamResponseError
from .limiter import CallRateLimiter, family_limiter
from .usage import TOKEN_PRICING, UsageEvent, UsageSink, compute_cost, emit

PRISM_MODEL = "sarvam-prism"
DEFAULT_TIMEOUT_SECONDS = 60.0  # Prism's own request limit


@dataclass(frozen=True)
class Decision:
    answers: dict[str, float]  # question id -> probability of yes
    input_tokens: int
    cost_inr: float
    latency_seconds: float


class SarvamDecisionsClient:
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
        self._limiter = limiter or family_limiter("prism")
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

    def yes_no(self, state: str, questions: dict[str, str]) -> Decision:
        """Ask yes/no questions about `state`. Returns the probability of yes for each question id."""
        if not isinstance(state, str) or not questions:
            raise ValueError("state must be a string and questions must not be empty")
        body = {qid: {"type": "noul", "instructions": text} for qid, text in questions.items()}
        sdk = self._client()
        started = self._clock()
        try:
            response, _ = call_with_retry(
                lambda: sdk.decisions.create(
                    model=PRISM_MODEL,
                    state=state,
                    questions=body,
                    request_options={"max_retries": 0, "timeout_in_seconds": int(self._timeout)},
                ),
                retry=self._retry,
                limiter=self._limiter,
                sleep=self._sleep,
                random_fn=self._random,
                label=f"model={PRISM_MODEL}",
            )
        except ValidationError:
            emit(self._on_usage, UsageEvent("prism", PRISM_MODEL, 0, "tokens", 0.0, self._clock() - started,
                                            "invalid_response"))
            raise SarvamResponseError("Prism response has an unexpected shape") from None
        except SarvamError as err:
            emit(self._on_usage, UsageEvent("prism", PRISM_MODEL, 0, "tokens", 0.0, self._clock() - started,
                                            _status_of(err)))
            raise
        latency = self._clock() - started
        usage = getattr(response, "usage", None)
        tokens = int(getattr(usage, "input_tokens", 0) or 0)
        cost = compute_cost(TOKEN_PRICING[PRISM_MODEL], tokens, 0) or 0.0
        answers_raw = getattr(response, "answers", None) or {}
        answers: dict[str, float] = {}
        for qid in questions:
            answer = answers_raw.get(qid) if isinstance(answers_raw, dict) else None
            p = getattr(answer, "noul", None)
            if p is None and isinstance(answer, dict):
                p = answer.get("noul")
            if not isinstance(p, (int, float)) or not 0 <= float(p) <= 1:
                emit(self._on_usage, UsageEvent("prism", PRISM_MODEL, tokens, "tokens", cost, latency, "invalid_answer"))
                raise SarvamResponseError("Prism response is missing an answer")
            answers[qid] = float(p)
        emit(self._on_usage, UsageEvent("prism", PRISM_MODEL, tokens, "tokens", cost, latency, "ok"))
        return Decision(answers=answers, input_tokens=tokens, cost_inr=cost, latency_seconds=latency)
