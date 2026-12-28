"""Sarvam Content Studio / Dubbing client through `client.dubbing` (`sarvamai` 0.1.52).

Verified directly against installed `sarvamai` 0.1.52 signatures and docs.sarvam.ai (2026-12-27):
- Target languages (12): en-IN, hi-IN, bn-IN, gu-IN, kn-IN, ml-IN, mr-IN, or-IN (NOT od-IN),
  pa-IN, ta-IN, te-IN, as-IN.
- Export options: "video", "audio", "srt".
- Flow: `create` -> `upload` (signed upload_url) -> `start` -> poll `get_live_status` -> `get_export_status`.
- Pricing: ₹40/min per target language on Pay as you go (excl. GST; free allowance may apply per account).
API keys and signed URLs are never logged.
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.config import Settings, get_settings

from .client import RetryPolicy, _status_of, call_with_retry
from .errors import SarvamError, SarvamResponseError, SarvamTransientError
from .limiter import CallRateLimiter, family_limiter
from .usage import UsageEvent, UsageSink, emit, product_cost_inr

DUBBING_MODEL = "content-studio-dubbing"
DUBBING_TARGET_CODES: tuple[str, ...] = (
    "en-IN",
    "hi-IN",
    "bn-IN",
    "gu-IN",
    "kn-IN",
    "ml-IN",
    "mr-IN",
    "or-IN",
    "pa-IN",
    "ta-IN",
    "te-IN",
    "as-IN",
)
DEFAULT_DUB_TARGETS: tuple[str, ...] = ("en-IN", "ta-IN")
ALLOWED_EXPORTS = frozenset({"video", "audio", "srt"})
MIN_POLL_SECONDS = 5.0
DEFAULT_TIMEOUT_SECONDS = 60.0
DEFAULT_JOB_TIMEOUT_SECONDS = 1800.0
TERMINAL_OK = frozenset({"completed"})
TERMINAL_FAIL = frozenset({"failed", "partial_failure", "deleted"})


@dataclass(frozen=True)
class DubbingJob:
    job_id: str
    upload_url: str | None


@dataclass(frozen=True)
class DubbingExport:
    export_type: str
    target_language: str
    status: str
    download_url: str | None


def _validate_targets(target_language_codes: Sequence[str]) -> list[str]:
    targets = list(dict.fromkeys(target_language_codes))
    if not targets:
        raise ValueError("at least one target language code is required")
    bad = [c for c in targets if c not in DUBBING_TARGET_CODES]
    if bad:
        raise ValueError(f"unsupported dubbing target language(s): {', '.join(bad)} (note: Odia is 'or-IN')")
    return targets


def _validate_exports(export_options: Sequence[str]) -> list[str]:
    opts = list(dict.fromkeys(export_options))
    if not opts:
        raise ValueError("at least one export option is required")
    bad = [o for o in opts if o not in ALLOWED_EXPORTS]
    if bad:
        raise ValueError(f"unsupported export option(s): {', '.join(bad)}")
    return opts


class SarvamDubbingClient:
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
        self._limiter = limiter or family_limiter("dubbing")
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
                label=f"model={DUBBING_MODEL} step={label}",
            )
        except ValidationError:
            raise SarvamResponseError("Dubbing response has an unexpected shape") from None
        return response

    def create_job(
        self,
        *,
        source_language_code: str,
        target_language_codes: Sequence[str],
        export_options: Sequence[str] = ("video", "srt"),
        voice_cloning: bool = True,
        job_name: str | None = None,
    ) -> DubbingJob:
        targets = _validate_targets(target_language_codes)
        exports = _validate_exports(export_options)
        sdk = self._client()
        kwargs: dict[str, Any] = {
            "source_language_code": source_language_code,
            "target_language_codes": targets,
            "export_options": exports,
            "voice_cloning": voice_cloning,
            "request_options": {"max_retries": 0, "timeout_in_seconds": int(self._timeout)},
        }
        if job_name:
            kwargs["job_name"] = job_name
        resp = self._call(lambda: sdk.dubbing.create(**kwargs), "create")
        data = getattr(resp, "data", None)
        job_id = getattr(data, "job_id", None)
        if not isinstance(job_id, str) or not job_id:
            raise SarvamResponseError("Dubbing create response missing job_id")
        return DubbingJob(job_id=job_id, upload_url=getattr(data, "upload_url", None))

    def upload(self, upload_url: str, path: Path, *, content_type: str = "video/mp4") -> None:
        if not upload_url:
            raise ValueError("upload_url is required")
        sdk = self._client()
        self._call(lambda: sdk.dubbing.upload(upload_url, path, content_type=content_type), "upload")

    def start(self, job_id: str) -> None:
        sdk = self._client()
        self._call(
            lambda: sdk.dubbing.start(
                job_id,
                request_options={"max_retries": 0, "timeout_in_seconds": int(self._timeout)},
            ),
            "start",
        )

    def get_status(self, job_id: str) -> tuple[str, int]:
        """Fetch the current `(status, progress)` for a dubbing job without waiting."""
        sdk = self._client()
        resp = self._call(
            lambda: sdk.dubbing.get_live_status(
                job_id,
                request_options={"max_retries": 0, "timeout_in_seconds": int(self._timeout)},
            ),
            "status",
        )
        data = getattr(resp, "data", None)
        state = str(getattr(data, "status", "") or "").lower()
        progress = int(getattr(data, "progress", 0) or 0)
        return state, progress

    def wait_for_completion(
        self,
        job_id: str,
        *,
        job_timeout: float = DEFAULT_JOB_TIMEOUT_SECONDS,
        on_progress: Callable[[str, int], None] | None = None,
    ) -> str:
        started = self._clock()
        while True:
            state, progress = self.get_status(job_id)
            if on_progress:
                on_progress(state, progress)
            if state in TERMINAL_OK:
                return state
            if state in TERMINAL_FAIL:
                raise SarvamResponseError(f"Dubbing job ended with status: {state}")
            if self._clock() - started >= job_timeout:
                raise SarvamTransientError("Dubbing job timed out")
            self._sleep(self._poll)

    def get_exports(self, job_id: str) -> list[DubbingExport]:
        sdk = self._client()
        resp = self._call(
            lambda: sdk.dubbing.get_export_status(
                job_id,
                request_options={"max_retries": 0, "timeout_in_seconds": int(self._timeout)},
            ),
            "export_status",
        )
        items = getattr(getattr(resp, "data", None), "exports", None) or []
        return [
            DubbingExport(
                export_type=str(getattr(item, "export_type", "")),
                target_language=str(getattr(item, "target_language", "")),
                status=str(getattr(item, "status", "")),
                download_url=getattr(item, "download_url", None),
            )
            for item in items
        ]

    def start_file(
        self,
        path: Path,
        *,
        source_language_code: str,
        target_language_codes: Sequence[str],
        export_options: Sequence[str] = ("video", "srt"),
        content_type: str = "video/mp4",
        voice_cloning: bool = True,
        estimated_minutes: float = 1.0,
        job_name: str | None = None,
    ) -> DubbingJob:
        """Create, upload, and start a dubbing job without polling for completion."""
        targets = _validate_targets(target_language_codes)
        started = self._clock()
        lang_minutes = max(estimated_minutes, 0.0) * len(targets)
        try:
            job = self.create_job(
                source_language_code=source_language_code,
                target_language_codes=targets,
                export_options=export_options,
                voice_cloning=voice_cloning,
                job_name=job_name,
            )
            if not job.upload_url:
                raise SarvamResponseError("Dubbing create response missing upload_url")
            self.upload(job.upload_url, path, content_type=content_type)
            self.start(job.job_id)
        except SarvamError as err:
            emit(
                self._on_usage,
                UsageEvent("dubbing", DUBBING_MODEL, 0.0, "lang_minutes", 0.0, self._clock() - started,
                           _status_of(err)),
            )
            raise
        cost = product_cost_inr("dubbing", DUBBING_MODEL, lang_minutes) or 0.0
        emit(
            self._on_usage,
            UsageEvent("dubbing", DUBBING_MODEL, lang_minutes, "lang_minutes", cost, self._clock() - started, "ok"),
        )
        return job

    def dub_file(
        self,
        path: Path,
        *,
        source_language_code: str,
        target_language_codes: Sequence[str],
        export_options: Sequence[str] = ("video", "srt"),
        content_type: str = "video/mp4",
        voice_cloning: bool = True,
        estimated_minutes: float = 1.0,
        job_name: str | None = None,
        job_timeout: float = DEFAULT_JOB_TIMEOUT_SECONDS,
        on_progress: Callable[[str, int], None] | None = None,
    ) -> tuple[str, list[DubbingExport]]:
        targets = _validate_targets(target_language_codes)
        started = self._clock()
        lang_minutes = max(estimated_minutes, 0.0) * len(targets)
        try:
            job = self.create_job(
                source_language_code=source_language_code,
                target_language_codes=targets,
                export_options=export_options,
                voice_cloning=voice_cloning,
                job_name=job_name,
            )
            if not job.upload_url:
                raise SarvamResponseError("Dubbing create response missing upload_url")
            self.upload(job.upload_url, path, content_type=content_type)
            self.start(job.job_id)
            self.wait_for_completion(job.job_id, job_timeout=job_timeout, on_progress=on_progress)
            exports = self.get_exports(job.job_id)
        except SarvamError as err:
            emit(
                self._on_usage,
                UsageEvent("dubbing", DUBBING_MODEL, 0.0, "lang_minutes", 0.0, self._clock() - started,
                           _status_of(err)),
            )
            raise
        cost = product_cost_inr("dubbing", DUBBING_MODEL, lang_minutes) or 0.0
        emit(
            self._on_usage,
            UsageEvent("dubbing", DUBBING_MODEL, lang_minutes, "lang_minutes", cost, self._clock() - started, "ok"),
        )
        return job.job_id, exports
