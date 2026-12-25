import pytest
from fastapi.testclient import TestClient

from app.config import AppConfig, Settings
from app.db import Base, make_engine
from app.main import create_app

ORIGIN = "http://localhost:3000"
PASSWORD = "correct-horse-battery"


@pytest.fixture
def config():
    return AppConfig(
        database_url="sqlite://",
        allowed_origins=(ORIGIN,),
        cookie_secure=False,
        session_days=14,
    )


@pytest.fixture
def app(config):
    engine = make_engine(config.database_url)
    Base.metadata.create_all(engine)
    return create_app(config, engine)


@pytest.fixture
def client(app):
    return TestClient(app, headers={"Origin": ORIGIN})


@pytest.fixture
def make_client(app):
    """Creates independent clients (separate cookie jars) against the same app."""

    def _make():
        return TestClient(app, headers={"Origin": ORIGIN})

    return _make


@pytest.fixture(autouse=True)
def no_real_key(monkeypatch):
    """Tests never depend on the developer's real key."""
    monkeypatch.setattr("app.main.get_settings", lambda: Settings(sarvam_api_key=None))


def register(client, email="a@example.com", password=PASSWORD):
    return client.post("/api/auth/register", json={"email": email, "password": password})
