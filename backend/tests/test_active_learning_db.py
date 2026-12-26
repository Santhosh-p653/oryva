"""Migration 0005 and the Phase 5 tables."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from app.db import make_engine

BACKEND = Path(__file__).resolve().parents[1]


def _cfg(url: str) -> Config:
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url)
    return cfg


def test_0005_adds_and_removes_only_the_phase_5_tables(tmp_path):
    url = f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    cfg = _cfg(url)
    engine = make_engine(url)

    command.upgrade(cfg, "0004")
    before = set(inspect(engine).get_table_names())
    assert "activity_attempts" not in before

    command.upgrade(cfg, "0005")
    after = set(inspect(engine).get_table_names())
    assert after - before == {"passage_key_ideas", "activity_attempts"}

    command.downgrade(cfg, "0004")
    assert set(inspect(engine).get_table_names()) == before
    # Phase 3 tables are untouched by the round trip.
    assert {"questions", "quiz_attempts", "baselines"} <= before
