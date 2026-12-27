"""`GET https://api.sarvam.ai/v2/models`: the Token Factory model list. Used only by the owner-run verify script.

Docs (checked 2026-12-27): https://docs.sarvam.ai/api-reference/chat/models-v2.md. The build-with-ai page says
the listing needs no key; the API reference lists the key header, so the key is sent when it is configured.
The response is `{"data": [{"id", "type", "access", "reasoning": {...}, ...}]}`.
"""

from __future__ import annotations

from typing import Any

import httpx

from app.config import Settings

MODELS_URL = "https://api.sarvam.ai/v2/models"


def list_models(settings: Settings | None = None, *, http: httpx.Client | None = None) -> dict[str, dict[str, Any]]:
    headers = {}
    if settings is not None and settings.ai_configured:
        headers["api-subscription-key"] = settings.require_sarvam_api_key().reveal()
    client = http or httpx.Client(timeout=15.0)
    try:
        response = client.get(MODELS_URL, headers=headers)
    finally:
        if http is None:
            client.close()
    response.raise_for_status()
    data = response.json().get("data")
    if not isinstance(data, list):
        raise ValueError("model list has no data")
    return {m["id"]: m for m in data if isinstance(m, dict) and isinstance(m.get("id"), str)}
