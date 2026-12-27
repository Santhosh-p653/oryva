"""Chat client for Sarvam, built on the official `sarvamai` SDK.

Endpoint: POST /v2/chat/completions through `client.chat.completions_v2`.
Default model: sarvam-105b. Look up other model IDs in the Sarvam docs before using them.
Auth: the SDK sends the key in the `api-subscription-key` header. The key comes from config.py only.

Behaviour added on top of the SDK:
- one timeout per request
- retry with exponential backoff and jitter for 429, 5xx, timeouts and connection errors
- no retry for 401/402/403 and other 4xx
- a client-side rate limiter
- validation of the response (content present, finish_reason == "stop")
- a usage and cost record per successful call

Prompts and responses are never logged.
"""

from __future__ import annotations

import logging
import random
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import httpx

from app.config import Settings, get_settings

from .errors import (
    SarvamAuthError,
    SarvamBadRequestError,
    SarvamError,
    SarvamInsufficientCreditsError,
    SarvamRateLimitedError,
    SarvamResponseError,
    SarvamTransientError,
)
from .limiter import CallRateLimiter
from .usage import Pricing, UsageEvent, UsageLog, UsageRecord, UsageSink, compute_cost, emit

logger = logging.getLogger("oryva.sarvam")

DEFAULT_MODEL = "sarvam-105b"
DEFAULT_TIMEOUT_SECONDS = 30.0
# Client-side guard, kept below Sarvam's Pay-as-you-go limit for sarvam-105b (60 requests per minute
# per account; https://docs.sarvam.ai/api/getting-started/rate-limits). Raise it after a plan upgrade.
DEFAULT_MAX_CALLS = 50
DEFAULT_PERIOD_SECONDS = 60.0
MAX_RETRY_AFTER_SECONDS = 30.0

_AUTH_STATUSES = {401, 403}
_TRANSIENT_STATUSES = {408, 500, 502, 503, 504}


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 3
    base_delay: float = 1.0
    max_delay: float = 8.0
    jitter: float = 0.25  # fraction of the delay, added at random


@dataclass(frozen=True)
class ChatResult:
    text: str
    model: str
    finish_reason: str
    response_id: str | None
    usage: UsageRecord


def _error_fields(body: Any) -> tuple[str | None, str | None]:
    """Return (error code, request id) from a Sarvam error body. Never the message text."""
    error = body.get("error") if isinstance(body, dict) else None
    if not isinstance(error, dict):
        return None, None
    code = error.get("code")
    request_id = error.get("request_id")
    return (
        code if isinstance(code, str) else None,
        request_id if isinstance(request_id, str) else None,
    )


def _retry_after(headers: Any) -> float | None:
    if not headers:
        return None
    lowered = {str(k).lower(): v for k, v in dict(headers).items()}
    raw = lowered.get("retry-after")
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    return value if value >= 0 else None


def map_api_error(err: Any) -> SarvamError:
    """Turn an SDK ApiError into one of our errors. Only status, code and request id are kept."""
    status = getattr(err, "status_code", None)
    code, request_id = _error_fields(getattr(err, "body", None))
    fields = {"status_code": status, "error_code": code, "request_id": request_id}
    text = f"Sarvam request failed: status={status} code={code} request_id={request_id}"

    if status in _AUTH_STATUSES:
        return SarvamAuthError(text, **fields)
    if status == 402:
        return SarvamInsufficientCreditsError(text, **fields)
    if status == 429:
        return SarvamRateLimitedError(
            text, retry_after=_retry_after(getattr(err, "headers", None)), **fields
        )
    if status in _TRANSIENT_STATUSES:
        return SarvamTransientError(text, **fields)
    return SarvamBadRequestError(text, **fields)


def backoff_delay(
    policy: RetryPolicy, attempt: int, retry_after: float | None, random_fn: Callable[[], float]
) -> float | None:
    """Backoff for the next try. None means the provider asked for too long a wait."""
    backoff = min(policy.base_delay * (2 ** (attempt - 1)), policy.max_delay)
    backoff += backoff * policy.jitter * random_fn()
    if retry_after is None:
        return backoff
    if retry_after > MAX_RETRY_AFTER_SECONDS:
        return None
    return max(backoff, retry_after)


def call_with_retry(
    call: Callable[[], Any],
    *,
    retry: RetryPolicy,
    limiter: CallRateLimiter,
    sleep: Callable[[float], None],
    random_fn: Callable[[], float],
    label: str,
) -> tuple[Any, int]:
    """Run one Sarvam SDK call under the limiter with retries. Returns (response, attempts).

    Shared by the chat and Dictate clients. 429, 408, 5xx, timeouts and connection errors are retried
    with backoff; 401, 402, 403 and other 4xx are not. Logs carry status, code and request id only.
    """
    failure: SarvamError | None = None
    for attempt in range(1, retry.max_attempts + 1):
        limiter.acquire()
        try:
            return call(), attempt
        except httpx.TimeoutException:
            failure = SarvamTransientError("Sarvam request timed out")
        except httpx.TransportError:
            failure = SarvamTransientError("Sarvam connection failed")
        except Exception as err:  # SDK ApiError and subclasses carry status_code
            if getattr(err, "status_code", None) is None:
                raise
            failure = map_api_error(err)

        logger.warning(
            "sarvam call failed %s attempt=%d/%d status=%s code=%s request_id=%s",
            label,
            attempt,
            retry.max_attempts,
            failure.status_code,
            failure.error_code,
            failure.request_id,
        )
        if not failure.retryable or attempt == retry.max_attempts:
            break
        delay = backoff_delay(retry, attempt, failure.retry_after, random_fn)
        if delay is None:
            break
        sleep(delay)

    assert failure is not None
    raise failure from None


def _status_of(err: SarvamError) -> str:
    """Short status for usage records: the HTTP status or the error class, never provider text."""
    return f"http_{err.status_code}" if err.status_code else type(err).__name__


def _validate_messages(messages: Sequence[dict[str, Any]]) -> None:
    if not messages:
        raise ValueError("messages must not be empty")
    for message in messages:
        if not isinstance(message, dict) or not isinstance(message.get("role"), str):
            raise ValueError("each message needs a string 'role'")
        if not isinstance(message.get("content"), str) or not message["content"].strip():
            raise ValueError("each message needs non-empty string 'content'")


class SarvamChatClient:
    def __init__(
        self,
        *,
        settings: Settings | None = None,
        model: str = DEFAULT_MODEL,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        retry: RetryPolicy | None = None,
        limiter: CallRateLimiter | None = None,
        pricing: Pricing | None = None,
        usage_log: UsageLog | None = None,
        sdk: Any = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        random_fn: Callable[[], float] = random.random,
        pricing_by_model: dict[str, Pricing] | None = None,
        limiters_by_model: dict[str, CallRateLimiter] | None = None,
        on_usage: UsageSink | None = None,
    ) -> None:
        self._settings = settings
        self._model = model
        self._timeout = timeout_seconds
        self._retry = retry or RetryPolicy()
        self._limiter = limiter or CallRateLimiter(DEFAULT_MAX_CALLS, DEFAULT_PERIOD_SECONDS)
        self._pricing = pricing
        # Open-weight models share one client but have their own price and rate-limit pool (ADR-008).
        self._pricing_by_model = dict(pricing_by_model or {})
        self._limiters_by_model = dict(limiters_by_model or {})
        self._on_usage = on_usage
        self.usage_log = usage_log or UsageLog()
        self._sdk = sdk
        self._sleep = sleep
        self._clock = clock
        self._random = random_fn

    def _client(self) -> Any:
        """Create the SDK client on first use, so the app can start without a key."""
        if self._sdk is None:
            from sarvamai import SarvamAI  # imported here so tests and the app load without it

            settings = self._settings or get_settings()
            key = settings.require_sarvam_api_key().reveal()
            self._sdk = SarvamAI(api_subscription_key=key, timeout=self._timeout)
        return self._sdk

    def complete(
        self,
        messages: Sequence[dict[str, Any]],
        *,
        max_tokens: int,
        temperature: float | None = None,
        reasoning_effort: str | None = None,
        model: str | None = None,
    ) -> ChatResult:
        """Send one chat request. `max_tokens` is required: reasoning tokens count against it."""
        _validate_messages(messages)
        if not isinstance(max_tokens, int) or isinstance(max_tokens, bool) or max_tokens < 1:
            raise ValueError("max_tokens must be a positive integer")

        sdk = self._client()  # raises AINotConfiguredError when there is no key
        used_model = model or self._model
        params: dict[str, Any] = {
            "messages": list(messages),
            "model": used_model,
            "max_tokens": max_tokens,
            # Our retry loop owns retries, so the SDK must not retry as well.
            "request_options": {"max_retries": 0, "timeout_in_seconds": int(self._timeout)},
        }
        if temperature is not None:
            params["temperature"] = temperature
        if reasoning_effort is not None:
            params["reasoning_effort"] = reasoning_effort

        started = self._clock()
        try:
            response, attempts = call_with_retry(
                lambda: sdk.chat.completions_v2(**params),
                retry=self._retry,
                limiter=self._limiters_by_model.get(used_model, self._limiter),
                sleep=self._sleep,
                random_fn=self._random,
                label=f"model={used_model}",
            )
        except SarvamError as err:
            emit(self._on_usage, UsageEvent("chat", used_model, 0, "tokens", 0.0, self._clock() - started,
                                            _status_of(err)))
            raise
        return self._finish(response, used_model, attempts, self._clock() - started)

    def _finish(self, response: Any, model: str, attempts: int, latency: float) -> ChatResult:
        usage = getattr(response, "usage", None)
        prompt = int(getattr(usage, "prompt_tokens", 0) or 0)
        completion = int(getattr(usage, "completion_tokens", 0) or 0)
        total = int(getattr(usage, "total_tokens", 0) or 0) or prompt + completion
        reasoning = int(
            getattr(getattr(usage, "completion_tokens_details", None), "reasoning_tokens", 0) or 0
        )
        cached = int(
            getattr(getattr(usage, "prompt_tokens_details", None), "cached_tokens", 0) or 0
        )
        pricing = self._pricing_by_model.get(model, self._pricing)
        cost = compute_cost(pricing, prompt, completion)
        record = UsageRecord(
            model=model,
            prompt_tokens=prompt,
            completion_tokens=completion,
            total_tokens=total,
            reasoning_tokens=reasoning,
            cached_tokens=cached,
            latency_seconds=latency,
            attempts=attempts,
            response_id=getattr(response, "id", None),
            cost=cost,
            currency=pricing.currency if pricing and cost is not None else None,
        )
        # Record before validating: a reply we reject was still billed.
        self.usage_log.add(record)
        finish = str(getattr((getattr(response, "choices", None) or [None])[0], "finish_reason", ""))
        emit(self._on_usage, UsageEvent("chat", model, total, "tokens", cost or 0.0, latency,
                                        "ok" if finish == "stop" else f"finish_{finish or 'none'}"))

        choices = getattr(response, "choices", None)
        if not choices:
            raise SarvamResponseError("Sarvam response has no choices")
        choice = choices[0]
        finish_reason = str(getattr(choice, "finish_reason", ""))
        message = getattr(choice, "message", None)
        text = getattr(message, "content", None)
        has_text = isinstance(text, str) and bool(text.strip())
        if finish_reason != "stop" or not has_text:
            # Safe detail only: no reply text, no reasoning text.
            raise SarvamResponseError(
                "Sarvam response is unusable: "
                f"finish_reason={finish_reason} has_text={has_text} "
                f"has_reasoning={bool(getattr(message, 'reasoning_content', None))} "
                f"completion_tokens={completion} reasoning_tokens={reasoning} "
                f"max_tokens_hit={finish_reason == 'length'}"
            )

        logger.info(
            "sarvam call ok model=%s attempts=%d tokens=%d latency=%.2fs",
            model,
            attempts,
            total,
            latency,
        )
        return ChatResult(
            text=text,
            model=model,
            finish_reason=finish_reason,
            response_id=record.response_id,
            usage=record,
        )
