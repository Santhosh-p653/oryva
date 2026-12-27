"""Saaras v4 batch speech-to-text client, for oral reading of a whole passage.

Docs (checked 2026-12-27): https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/batch-api.md,
https://docs.sarvam.ai/api/getting-started/rate-limits.md and https://docs.sarvam.ai/api/speech-to-text/faq
- `client.speech_to_text_job.create_job(model="saaras:v4", mode="verbatim", language_code=...)`, then
  `upload_files`, `start`, poll `get_status`, then `download_outputs` and read `transcript` from the JSON.
- `mode="verbatim"` keeps fillers and repetitions, which oral-reading alignment needs.
- Up to 2 hours per file and 20 files per job. No upload size limit is documented; Oryva caps uploads itself.
- Batch calls, polls included, share 20 requests/min on Pay as you go (we use 15). Poll every 5 s or slower.
- ₹0.49 per audio minute, billed per second.
Dictate stays the tool for short spoken answers. Audio files are deleted after upload. Text is never logged.
"""

from __future__ import annotations

import json
import random
import shutil
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.config import Settings, get_settings
from app.languages.codes import api_code

from .client import RetryPolicy, _status_of, call_with_retry
from .errors import SarvamError, SarvamResponseError, SarvamTransientError
from .limiter import CallRateLimiter, family_limiter
from .usage import UsageEvent, UsageSink, emit, product_cost_inr

STT_MODEL = "saaras:v4"
STT_MODE = "verbatim"
MIN_POLL_SECONDS = 5.0
DEFAULT_TIMEOUT_SECONDS = 60.0
DEFAULT_JOB_TIMEOUT_SECONDS = 900.0


@dataclass(frozen=True)
class BatchTranscript:
    job_id: str
    transcript: str
    language_code: str
    audio_seconds: float
    cost_inr: float


class SarvamBatchSTTClient:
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
        self._limiter = limiter or family_limiter("stt_batch")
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
                fn, retry=self._retry, limiter=self._limiter, sleep=self._sleep, random_fn=self._random,
                label=f"model={STT_MODEL} step={label}",
            )
        except ValidationError:
            raise SarvamResponseError("Batch STT response has an unexpected shape") from None
        return response

    def transcribe_file(
        self, audio_path: Path, *, language: str, audio_seconds: float, job_timeout: float = DEFAULT_JOB_TIMEOUT_SECONDS,
        on_job: Callable[[str], None] | None = None,
    ) -> BatchTranscript:
        """Run one batch job for one file and wait for it. Blocking: run it in a background thread.

        `audio_seconds` is used for the cost estimate only; Sarvam bills the real duration.
        """
        code = api_code("stt_batch", language)
        sdk = self._client()
        started = self._clock()
        try:
            job = self._call(
                lambda: sdk.speech_to_text_job.create_job(model=STT_MODEL, mode=STT_MODE, language_code=code),
                "create",
            )
            job_id = job.job_id
            if on_job:
                on_job(job_id)
            self._call(lambda: job.upload_files(file_paths=[str(audio_path)]), "upload")
            self._call(job.start, "start")
            state = ""
            while True:
                status = self._call(job.get_status, "status")
                state = str(getattr(status, "job_state", "") or "").lower()
                if state in {"completed", "failed"}:
                    break
                if self._clock() - started > job_timeout:
                    raise SarvamTransientError("Batch STT job did not finish in time")
                self._sleep(self._poll)
            if state == "failed" or not getattr(status, "successful_files_count", 0):
                raise SarvamResponseError("Batch STT job failed")
            transcript = self._download(job)
        except RuntimeError as err:  # the SDK raises RuntimeError for a failed upload
            emit(self._on_usage, UsageEvent("stt_batch", STT_MODEL, 0, "seconds", 0.0, self._clock() - started,
                                            "upload_failed"))
            raise SarvamTransientError("Batch STT upload failed") from err
        except SarvamError as err:
            emit(self._on_usage, UsageEvent("stt_batch", STT_MODEL, 0, "seconds", 0.0, self._clock() - started,
                                            _status_of(err)))
            raise
        cost = product_cost_inr("stt_batch", STT_MODEL, audio_seconds) or 0.0
        emit(self._on_usage, UsageEvent("stt_batch", STT_MODEL, audio_seconds, "seconds", cost,
                                        self._clock() - started, "ok"))
        return BatchTranscript(job_id, transcript, code, audio_seconds, cost)

    def _download(self, job: Any) -> str:
        out_dir = Path(tempfile.mkdtemp(prefix="oryva-stt-"))
        try:
            self._call(lambda: job.download_outputs(output_dir=str(out_dir)), "download")
            files = sorted(out_dir.glob("*.json"))
            if not files:
                raise SarvamResponseError("Batch STT job has no output file")
            data = json.loads(files[0].read_text(encoding="utf-8"))
            transcript = data.get("transcript") if isinstance(data, dict) else None
            if not isinstance(transcript, str):
                raise SarvamResponseError("Batch STT output has no transcript")
            return transcript
        except json.JSONDecodeError:
            raise SarvamResponseError("Batch STT output is not JSON") from None
        finally:
            shutil.rmtree(out_dir, ignore_errors=True)
