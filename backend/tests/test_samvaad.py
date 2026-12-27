"""Offline tests for the Sarvam Voice Agent (Samvaad) signed-URL proxy and routes.

No network calls leave the process; every test uses fake keys and mock HTTP transports.
"""

from __future__ import annotations

import httpx
import pytest

from app.ai.sarvam import CallRateLimiter, RetryPolicy, SamvaadClient, SarvamAuthError, SarvamResponseError
from app.config import SecretStr, Settings
from conftest import register

FAKE = Settings(sarvam_api_key=SecretStr("test-key-do-not-use"))
NO_RETRY = RetryPolicy(max_attempts=1)
FAST = CallRateLimiter(1000, 1.0)
ORG = "019f07cc-8858-7364-ae03-677a22cb40dd"
WS = "019f07cc-885e-7881-8746-ab930c558cf2"
APP = "Conversatio-d666aaff-42b8"


def _mock_client(handler, *, on_usage=None):
    transport = httpx.MockTransport(handler)
    return SamvaadClient(
        settings=FAKE,
        retry=NO_RETRY,
        limiter=FAST,
        http_client=httpx.Client(transport=transport),
        on_usage=on_usage,
    )


def test_samvaad_client_fetches_signed_url_with_x_api_key():
    seen = {}
    events = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["api_key"] = request.headers.get("X-API-Key")
        return httpx.Response(200, json={"url": "wss://apps.sarvam.ai/ws?sig=abc", "reference_id": "ref-123"})

    client = _mock_client(handler, on_usage=events.append)
    session = client.get_signed_url(org_id=ORG, workspace_id=WS, app_id=APP, interaction_type="call")
    assert session.url == "wss://apps.sarvam.ai/ws?sig=abc"
    assert session.reference_id == "ref-123"
    assert seen["url"] == f"https://apps.sarvam.ai/api/app-runtime/orgs/{ORG}/workspaces/{WS}/apps/{APP}/url?interaction_type=call"
    assert seen["api_key"] == "test-key-do-not-use"
    assert events and events[0].product == "samvaad" and events[0].status == "ok"


def test_samvaad_client_rejects_bad_shape_non_wss_and_auth_error():
    def bad_url(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"url": "http://insecure.example/ws", "reference_id": "ref-1"})

    with pytest.raises(SarvamResponseError):
        _mock_client(bad_url).get_signed_url(org_id=ORG, workspace_id=WS, app_id=APP)

    def unauth(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": {"code": "unauthorized"}})

    with pytest.raises(SarvamAuthError):
        _mock_client(unauth).get_signed_url(org_id=ORG, workspace_id=WS, app_id=APP)

    with pytest.raises(ValueError):
        _mock_client(bad_url).get_signed_url(org_id=ORG, workspace_id=WS, app_id=APP, interaction_type="video")


def test_samvaad_proxy_routes_enforce_auth_allowlist_and_never_leak_key(client, app):
    app.state.samvaad_org_id = ORG
    app.state.samvaad_workspace_id = WS
    app.state.samvaad_app_id = APP
    app.state.samvaad_client = _mock_client(
        lambda req: httpx.Response(200, json={"url": "wss://apps.sarvam.ai/ws?sig=ok", "reference_id": "ref-9"})
    )

    assert client.get("/api/sarvam/config").status_code == 401
    assert client.get(f"/api/sarvam/orgs/{ORG}/workspaces/{WS}/apps/{APP}/url").status_code == 401

    register(client)

    cfg = client.get("/api/sarvam/config")
    assert cfg.status_code == 200
    body = cfg.json()
    assert body["org_id"] == ORG and body["workspace_id"] == WS and body["app_id"] == APP
    assert "api_key" not in str(body).lower()
    assert "test-key-do-not-use" not in str(body)

    wrong = client.get(f"/api/sarvam/orgs/{ORG}/workspaces/{WS}/apps/other-app/url")
    assert wrong.status_code == 403

    ok = client.get(f"/api/sarvam/orgs/{ORG}/workspaces/{WS}/apps/{APP}/url?interaction_type=call")
    assert ok.status_code == 200
    assert ok.json() == {"url": "wss://apps.sarvam.ai/ws?sig=ok", "reference_id": "ref-9"}
