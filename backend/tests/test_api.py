import pytest

from app.config import Settings, SecretStr
from app.security import RateLimiter, hash_password, verify_password
from conftest import ORIGIN, PASSWORD, register

VALID_SETTINGS = {
    "language_preference": "ta",
    "goal": "study",
    "font_family": "serif",
    "font_size": 22,
    "line_height": 1.8,
    "letter_spacing": 0.02,
    "orientation": "portrait",
    "theme": "dark",
    "default_mode": "rsvp",
    "target_wpm": 300,
    "onboarding_completed": True,
    "support_language": "en",
}


def test_health_exposes_only_boolean(client, monkeypatch):
    body = client.get("/health").json()
    assert body == {"status": "ok", "ai_configured": False}
    monkeypatch.setattr("app.main.get_settings", lambda: Settings(sarvam_api_key=SecretStr("test-key-do-not-use")))
    body = client.get("/health").json()
    assert body["ai_configured"] is True
    assert "test-key-do-not-use" not in str(body)


# --- auth -------------------------------------------------------------------------------


def test_register_login_me_logout(client):
    r = register(client)
    assert r.status_code == 201
    assert set(r.json()) == {"id", "email"}
    assert "HttpOnly" in r.headers["set-cookie"] and "samesite=lax" in r.headers["set-cookie"].lower()
    assert client.get("/api/auth/me").json()["email"] == "a@example.com"

    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401

    r = client.post("/api/auth/login", json={"email": "A@Example.com", "password": PASSWORD})
    assert r.status_code == 200
    assert client.get("/api/auth/me").status_code == 200


def test_logout_invalidates_server_side(client):
    register(client)
    token = client.cookies.get("oryva_session")
    client.post("/api/auth/logout")
    client.cookies.set("oryva_session", token)
    assert client.get("/api/auth/me").status_code == 401


def test_duplicate_email_rejected(make_client):
    assert register(make_client()).status_code == 201
    assert register(make_client()).status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "not-an-email", "password": PASSWORD},
        {"email": "a@example.com", "password": "short"},
        {"email": "a@example.com", "password": "x" * 129},
        {"email": "a@example.com"},
        {"email": "a@example.com", "password": PASSWORD, "extra": 1},
    ],
)
def test_register_validation(client, payload):
    assert client.post("/api/auth/register", json=payload).status_code == 422


def test_login_errors_are_generic(client):
    register(client)
    client.post("/api/auth/logout")
    wrong_pw = client.post("/api/auth/login", json={"email": "a@example.com", "password": "wrong-password-1"})
    no_user = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "wrong-password-1"})
    assert wrong_pw.status_code == no_user.status_code == 401
    assert wrong_pw.json() == no_user.json()


def test_no_hash_or_password_in_any_response(client):
    r1 = register(client)
    r2 = client.get("/api/auth/me")
    r3 = client.get("/api/settings")
    for r in (r1, r2, r3):
        text = r.text.lower()
        assert "argon2" not in text and "password" not in text and PASSWORD not in r.text


def test_csrf_origin_check(client):
    register(client)
    bad = client.post("/api/settings/reset", headers={"Origin": "https://evil.example"})
    assert bad.status_code == 403
    missing = client.post("/api/settings/reset", headers={"Origin": ""})
    assert missing.status_code == 403
    assert client.post("/api/settings/reset").status_code == 200


def test_unauthenticated_access_denied(client):
    assert client.get("/api/settings").status_code == 401
    assert client.put("/api/settings", json=VALID_SETTINGS).status_code == 401
    assert client.post("/api/settings/reset").status_code == 401


def test_login_rate_limited(client):
    for _ in range(10):
        client.post("/api/auth/login", json={"email": "x@example.com", "password": "wrong-password-1"})
    r = client.post("/api/auth/login", json={"email": "x@example.com", "password": "wrong-password-1"})
    assert r.status_code == 429


def test_register_rate_limited(client):
    codes = [
        client.post("/api/auth/register", json={"email": f"u{i}@example.com", "password": PASSWORD}).status_code
        for i in range(6)
    ]
    assert codes[:5] == [201] * 5 and codes[5] == 429


# --- settings ---------------------------------------------------------------------------


def test_new_user_gets_defaults(client):
    register(client)
    s = client.get("/api/settings").json()
    assert s["language_preference"] == "en"
    assert s["target_wpm"] == 200
    assert s["onboarding_completed"] is False


def test_update_and_read_settings(client):
    register(client)
    assert client.put("/api/settings", json=VALID_SETTINGS).status_code == 200
    assert client.get("/api/settings").json() == VALID_SETTINGS


@pytest.mark.parametrize(
    "change",
    [
        {"language_preference": "fr"},
        {"font_family": "comic-sans"},
        {"font_size": 5},
        {"font_size": 99},
        {"line_height": 0.5},
        {"letter_spacing": 5},
        {"target_wpm": 10},
        {"target_wpm": 5000},
        {"theme": "neon"},
        {"default_mode": "turbo"},
        {"orientation": "upside-down"},
    ],
)
def test_settings_validation(client, change):
    register(client)
    assert client.put("/api/settings", json={**VALID_SETTINGS, **change}).status_code == 422


def test_settings_reject_unknown_and_missing_fields(client):
    register(client)
    assert client.put("/api/settings", json={**VALID_SETTINGS, "user_id": "x"}).status_code == 422
    partial = {k: v for k, v in VALID_SETTINGS.items() if k != "theme"}
    assert client.put("/api/settings", json=partial).status_code == 422


def test_reset_resets_typography_only(client):
    register(client)
    client.put("/api/settings", json=VALID_SETTINGS)
    s = client.post("/api/settings/reset").json()
    assert s["font_size"] == 20 and s["font_family"] == "system" and s["theme"] == "system"
    assert s["target_wpm"] == 300 and s["language_preference"] == "ta" and s["onboarding_completed"] is True


def test_target_wpm_never_changes_on_its_own(client):
    register(client)
    client.put("/api/settings", json={**VALID_SETTINGS, "target_wpm": 321})
    client.post("/api/settings/reset")
    client.get("/api/settings")
    assert client.get("/api/settings").json()["target_wpm"] == 321


def test_user_isolation(make_client):
    a, b = make_client(), make_client()
    register(a, "a@example.com")
    register(b, "b@example.com")
    a.put("/api/settings", json=VALID_SETTINGS)

    assert b.get("/api/settings").json()["target_wpm"] == 200  # B sees only B's data
    b.put("/api/settings", json={**VALID_SETTINGS, "target_wpm": 111})
    assert a.get("/api/settings").json()["target_wpm"] == 300
    assert a.get("/api/auth/me").json()["email"] == "a@example.com"

    # A's session token never gives B's identity, and vice versa
    a.cookies.set("oryva_session", b.cookies.get("oryva_session"))
    assert a.get("/api/auth/me").json()["email"] == "b@example.com"


# --- security helpers -------------------------------------------------------------------


def test_password_hashing():
    h = hash_password(PASSWORD)
    assert h != PASSWORD and h.startswith("$argon2")
    assert verify_password(h, PASSWORD)
    assert not verify_password(h, "other-password-1")
    assert not verify_password(None, PASSWORD)


def test_rate_limiter_window_with_fake_clock():
    now = [0.0]
    limiter = RateLimiter(limit=2, window=10, clock=lambda: now[0])
    assert limiter.allow("k") and limiter.allow("k")
    assert not limiter.allow("k")
    now[0] = 11
    assert limiter.allow("k")
    assert limiter.allow("other")


def test_cors_allows_only_configured_origin(client):
    r = client.options(
        "/api/auth/me",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in r.headers
    assert ORIGIN


def test_delete_account_requires_password_and_removes_user(client):
    assert client.request("DELETE", "/api/auth/me", json={"password": PASSWORD}).status_code == 401
    register(client, "bye@example.com")
    bad = client.request("DELETE", "/api/auth/me", json={"password": "wrong-password"})
    assert bad.status_code == 401
    assert client.get("/api/auth/me").status_code == 200

    ok = client.request("DELETE", "/api/auth/me", json={"password": PASSWORD})
    assert ok.status_code == 204
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/login", json={"email": "bye@example.com", "password": PASSWORD}).status_code == 401
