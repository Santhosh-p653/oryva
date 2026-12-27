"""Sarvam Document AI parse client (`/doc-ai/v1/job/parse`) through `client.doc_ai`.

Docs (checked 2026-12-27): https://docs.sarvam.ai/api/getting-started/models and sarvamai 0.1.52 types.
- `client.doc_ai.parse(file=[...], language=..., output_format="md")` starts an async job.
- Poll `get_status(job_id)` every 5 s or slower until a terminal status, then call `get_results(job_id, format="md")`.
- Billed per page: ₹0.50 per page for Parse on Pay as you go (excl. GST).
- Document AI has its own dashboard rate limit; we use a conservative 15 calls/min limiter.
Document contents and filenames are never logged.
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.config import Settings, get_settings
from app.languages.codes import api_code
from app.text_metrics import normalize

from .client import RetryPolicy, _status_of, call_with_retry
from .errors import SarvamError, SarvamResponseError, SarvamTransientError
from .limiter import CallRateLimiter, family_limiter
from .usage import UsageEvent, UsageSink, emit, product_cost_inr

DOC_AI_MODEL = "doc-ai-parse"
MIN_POLL_SECONDS = 5.0
DEFAULT_TIMEOUT_SECONDS = 30.0
DEFAULT_JOB_TIMEOUT_SECONDS = 90.0

TERMINAL_OK = frozenset({"completed", "partially_completed", "done", "succeeded"})
TERMINAL_FAIL = frozenset({"failed", "rejected", "error", "cancelled"})


@dataclass(frozen=True)
class ParsedDocument:
    job_id: str
    text: str
    language_code: str
    pages: int
    cost_inr: float


def _extract_text(results: Any) -> tuple[str, int]:
    """Pull ordered block text from `DocAiGetResultsResponse_Digitise`."""
    documents = getattr(results, "documents", None) or []
    parts: list[str] = []
    counted_pages = 0
    for doc in documents:
        pages = getattr(doc, "pages", None) or []
        counted_pages += getattr(doc, "page_count", None) or len(pages)
        ordered_pages = sorted(pages, key=lambda p: (getattr(p, "page_num", None) or 0))
        for page in ordered_pages:
            blocks = getattr(page, "blocks", None) or []
            ordered_blocks = sorted(blocks, key=lambda b: (getattr(b, "reading_order", None) or 0))
            page_texts = [
                normalize(t).strip()
                for b in ordered_blocks
                if isinstance((t := getattr(b, "text", None)), str) and t.strip()
            ]
            if page_texts:
                parts.append("\n\n".join(page_texts))
    usage = getattr(results, "usage", None)
    usage_pages = (
        getattr(usage, "pages_processed", None)
        or getattr(usage, "pages_succeeded", None)
        or getattr(usage, "pages_total", None)
        or counted_pages
    )
    return "\n\n".join(parts).strip(), max(int(usage_pages or 0), 1 if parts else 0)


class SarvamDocAIClient:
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
        poll_seconds: float = MIN_POLL_SECONDS,
    ) -> None:
        if poll_seconds < MIN_POLL_SECONDS:
            raise ValueError("poll every 5 seconds or slower")
        self._settings = settings
        self._timeout = timeout_seconds
        self._retry = retry or RetryPolicy()
        self._limiter = limiter or family_limiter("doc_ai")
        self._sdk = sdk
        self._sleep = sleep
        self._clock = clock
        self._random = random_fn
        self._on_usage = on_usage
        self._poll = poll_seconds

    def _client(self) -> Any:
        if self._sdk is None:
            from sarvamai import SarvamAI

            key = (self._settings or get_settings()).require_sarvam_api_key().reveal()
            self._sdk = SarvamAI(api_subscription_key=key, timeout=self._timeout)
        return self._sdk

    def _call(self, fn: Callable[[], Any], label: str) -> Any:
        try:
            response, _ = call_with_retry(
                fn,
                retry=self._retry,
                limiter=self._limiter,
                sleep=self._sleep,
                random_fn=self._random,
                label=f"model={DOC_AI_MODEL} step={label}",
            )
        except ValidationError:
            raise SarvamResponseError("Document AI response has an unexpected shape") from None
        return response

    def parse_file(
        self,
        path: Path,
        *,
        language: str,
        content_type: str = "application/pdf",
        job_timeout: float = DEFAULT_JOB_TIMEOUT_SECONDS,
    ) -> ParsedDocument:
        """Upload one file to Document AI Parse, poll until complete, and return normalized text."""
        code = api_code("doc_ai", language)
        sdk = self._client()
        started = self._clock()
        raw_bytes = path.read_bytes()
        try:
            job = self._call(
                lambda: sdk.doc_ai.parse(
                    file=[(f"document{path.suffix or '.pdf'}", raw_bytes, content_type)],
                    language=code,
                    output_format="md",
                    request_options={"max_retries": 0, "timeout_in_seconds": int(self._timeout)},
                ),
                "parse",
            )
            job_id = getattr(job, "job_id", None)
            if not isinstance(job_id, str) or not job_id:
                raise SarvamResponseError("Document AI job response has no job_id")
            while True:
                status_resp = self._call(
                    lambda: sdk.doc_ai.get_status(
                        job_id,
                        request_options={"max_retries": 0, "timeout_in_seconds": int(self._timeout)},
                    ),
                    "status",
                )
                state = str(getattr(status_resp, "status", "") or "").lower()
                if state in TERMINAL_OK:
                    break
                if state in TERMINAL_FAIL:
                    raise SarvamResponseError("Document AI job failed")
                if self._clock() - started >= job_timeout:
                    raise SarvamTransientError("Document AI job timed out")
                self._sleep(self._poll)
            results = self._call(
                lambda: sdk.doc_ai.get_results(
                    job_id,
                    format="md",
                    request_options={"max_retries": 0, "timeout_in_seconds": int(self._timeout)},
                ),
                "results",
            )
        except SarvamError as err:
            emit(
                self._on_usage,
                UsageEvent("doc_ai", DOC_AI_MODEL, 0, "pages", 0.0, self._clock() - started, _status_of(err)),
            )
            raise
        text, pages = _extract_text(results)
        cost = product_cost_inr("doc_ai", DOC_AI_MODEL, pages) or 0.0
        if not text:
            emit(
                self._on_usage,
                UsageEvent("doc_ai", DOC_AI_MODEL, pages, "pages", cost, self._clock() - started, "empty_text"),
            )
            raise SarvamResponseError("Document AI returned no readable text")
        emit(
            self._on_usage,
            UsageEvent("doc_ai", DOC_AI_MODEL, pages, "pages", cost, self._clock() - started, "ok"),
        )
        return ParsedDocument(job_id=job_id, text=text, language_code=code, pages=pages, cost_inr=cost)
