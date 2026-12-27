"""Sarvam Voice Agent (Samvaad) signed-URL proxy client.

Verified directly against `@sarvam/voice-agents-sdk` v0.0.42 (`dist/modules/socket-manager.js`):
- Upstream endpoint:
  `GET https://apps.sarvam.ai/api/app-runtime/orgs/{org_id}/workspaces/{workspace_id}/apps/{app_id}/url`
  with optional query params `interaction_type` (`call` | `chat`) and `version`.
- Auth header: `X-API-Key: <SARVAM_API_KEY>` (kept strictly server-side; never exposed to browsers).
- Expected JSON response: `{"url": "wss://...", "reference_id": "..."}`.

Neither the API key nor the signed WebSocket URL is ever logged.
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx

from app.config import Settings, get_settings

from .client import RetryPolicy, _status_of, call_with_retry, map_api_error
from .errors import SarvamError, SarvamResponseError
from .limiter import CallRateLimiter, family_limiter
from .usage import UsageEvent, UsageSink, emit

SAMVAAD_BASE_URL = "https://apps.sarvam.ai/api/app-runtime/"
SAMVAAD_MODEL = "samvaad-voice-agent"
DEFAULT_TIMEOUT_SECONDS = 20.0
ALLOWED_INTERACTION_TYPES = frozenset({"call", "chat"})


@dataclass(frozen=True)
class SamvaadSession:
    url: str
    reference_id: str


class _HttpStatusError(Exception):
    def __init__(self, response: httpx.Response) -> None:
        super().__init__(f"status {response.status_code}")
        self.status_code = response.status_code
        self.headers = dict(response.headers)
        try:
            self.body = response.json()
        except ValueError:
            self.body = {}


class SamvaadClient:
    def __init__(
        self,
        *,
        settings: Settings | None = None,
        base_url: str = SAMVAAD_BASE_URL,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        retry: RetryPolicy | None = None,
        limiter: CallRateLimiter | None = None,
        http_client: httpx.Client | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        random_fn: Callable[[], float] = random.random,
        on_usage: UsageSink | None = None,
    ) -> None:
        self._settings = settings
        self._base_url = base_url if base_url.endswith("/") else f"{base_url}/"
        self._timeout = timeout_seconds
        self._retry = retry or RetryPolicy()
        self._limiter = limiter or family_limiter("samvaad")
        self._http = http_client
        self._sleep = sleep
        self._clock = clock
        self._random = random_fn
        self._on_usage = on_usage

    def _client(self) -> httpx.Client:
        if self._http is None:
            self._http = httpx.Client(timeout=self._timeout)
        return self._http

    def get_signed_url(
        self,
        *,
        org_id: str,
        workspace_id: str,
        app_id: str,
        interaction_type: str = "call",
        version: int | None = None,
    ) -> SamvaadSession:
        if not org_id or not workspace_id or not app_id:
            raise ValueError("org_id, workspace_id and app_id are required")
        if interaction_type not in ALLOWED_INTERACTION_TYPES:
            raise ValueError("interaction_type must be 'call' or 'chat'")
        if version is not None and (not isinstance(version, int) or isinstance(version, bool) or version < 1):
            raise ValueError("version must be a positive integer")

        key = (self._settings or get_settings()).require_sarvam_api_key().reveal()
        url = f"{self._base_url}orgs/{org_id}/workspaces/{workspace_id}/apps/{app_id}/url"
        params: dict[str, Any] = {"interaction_type": interaction_type}
        if version is not None:
            params["version"] = str(version)

        http = self._client()
        started = self._clock()

        def _fetch() -> httpx.Response:
            resp = http.get(url, params=params, headers={"X-API-Key": key})
            if resp.status_code >= 400:
                raise _HttpStatusError(resp)
            return resp

        try:
            response, _ = call_with_retry(
                _fetch,
                retry=self._retry,
                limiter=self._limiter,
                sleep=self._sleep,
                random_fn=self._random,
                label=f"model={SAMVAAD_MODEL}",
            )
        except SarvamError as err:
            emit(
                self._on_usage,
                UsageEvent("samvaad", SAMVAAD_MODEL, 0, "sessions", 0.0, self._clock() - started, _status_of(err)),
            )
            raise

        try:
            data = response.json()
        except ValueError:
            emit(
                self._on_usage,
                UsageEvent("samvaad", SAMVAAD_MODEL, 0, "sessions", 0.0, self._clock() - started, "invalid_json"),
            )
            raise SarvamResponseError("Voice agent response was not valid JSON") from None

        ws_url = data.get("url") if isinstance(data, dict) else None
        ref_id = data.get("reference_id") if isinstance(data, dict) else None
        if (
            not isinstance(ws_url, str)
            or not ws_url.startswith("wss://")
            or not isinstance(ref_id, str)
            or not ref_id.strip()
        ):
            emit(
                self._on_usage,
                UsageEvent("samvaad", SAMVAAD_MODEL, 0, "sessions", 0.0, self._clock() - started, "invalid_shape"),
            )
            raise SarvamResponseError("Voice agent response missing signed WebSocket URL or reference_id")

        emit(
            self._on_usage,
            UsageEvent("samvaad", SAMVAAD_MODEL, 1, "sessions", 0.0, self._clock() - started, "ok"),
        )
        return SamvaadSession(url=ws_url, reference_id=ref_id)
