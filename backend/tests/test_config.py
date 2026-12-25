import logging
import pickle

import pytest

from app import config as cfg
from app.config import (
    PLACEHOLDER_VALUE,
    AINotConfiguredError,
    RedactingFilter,
    SecretStr,
    Settings,
    load_settings,
    normalize_key,
)

FAKE = "test-key-do-not-use"


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)


def write_env(tmp_path, text):
    path = tmp_path / ".env"
    path.write_text(text, encoding="utf-8")
    return path


def test_loads_from_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("SARVAM_API_KEY", FAKE)
    settings = load_settings(tmp_path / "missing.env")
    assert settings.sarvam_api_key.reveal() == FAKE
    assert settings.ai_configured


def test_loads_from_temporary_env_file(monkeypatch, tmp_path):
    path = write_env(tmp_path, f"SARVAM_API_KEY={FAKE}\n")
    settings = load_settings(path)
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)  # undo what load_dotenv set
    assert settings.sarvam_api_key.reveal() == FAKE


def test_environment_wins_over_file(monkeypatch, tmp_path):
    monkeypatch.setenv("SARVAM_API_KEY", "from-environment")
    path = write_env(tmp_path, f"SARVAM_API_KEY={FAKE}\n")
    assert load_settings(path).sarvam_api_key.reveal() == "from-environment"


@pytest.mark.parametrize("raw", [None, "", "   ", "\t\n", PLACEHOLDER_VALUE, f"  {PLACEHOLDER_VALUE} "])
def test_missing_empty_whitespace_placeholder_are_missing(raw):
    assert normalize_key(raw) is None


def test_placeholder_in_file_is_missing(monkeypatch, tmp_path):
    path = write_env(tmp_path, f"SARVAM_API_KEY={PLACEHOLDER_VALUE}\n")
    settings = load_settings(path)
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    assert settings.sarvam_api_key is None and not settings.ai_configured


def test_no_file_no_variable_does_not_raise(tmp_path):
    assert load_settings(tmp_path / "nope.env").sarvam_api_key is None


def test_secret_never_in_repr_str_format():
    secret = SecretStr(FAKE)
    assert repr(secret) == str(secret) == f"{secret}" == "%s" % secret == "***"
    assert FAKE not in repr(Settings(sarvam_api_key=secret))


def test_secret_cannot_be_pickled():
    with pytest.raises(TypeError):
        pickle.dumps(SecretStr(FAKE))


def test_error_names_variable_not_value():
    with pytest.raises(AINotConfiguredError) as info:
        Settings(sarvam_api_key=None).require_sarvam_api_key()
    assert "SARVAM_API_KEY" in str(info.value)


def test_logs_do_not_contain_key(caplog):
    logger = logging.getLogger("redaction-test")
    handler = logging.StreamHandler()
    handler.addFilter(RedactingFilter(FAKE))
    caplog.handler.addFilter(RedactingFilter(FAKE))
    with caplog.at_level(logging.INFO, logger="redaction-test"):
        logger.info("key is %s", FAKE)
        logger.info(f"inline {FAKE}")
    assert FAKE not in caplog.text
    assert "***" in caplog.text


def test_module_constants():
    assert cfg.ENV_VAR_NAME == "SARVAM_API_KEY"
