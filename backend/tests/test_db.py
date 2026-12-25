from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from app import repository as repo
from app.db import Base, make_engine, make_session_factory

BACKEND = Path(__file__).resolve().parents[1]


def test_migration_applies_cleanly_and_matches_models(tmp_path):
    url = f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(cfg, "head")

    engine = make_engine(url)
    tables = set(inspect(engine).get_table_names())
    assert {"users", "user_settings", "auth_sessions"} <= tables
    for table in Base.metadata.tables.values():
        migrated = {c["name"] for c in inspect(engine).get_columns(table.name)}
        assert migrated == {c.name for c in table.columns}, table.name

    command.downgrade(cfg, "base")
    assert "users" not in inspect(engine).get_table_names()


def test_create_and_read_round_trip_and_unique_email():
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    db = make_session_factory(engine)()
    user = repo.create_user(db, "a@example.com", "hash")
    assert repo.get_user_by_email(db, "a@example.com").id == user.id
    assert repo.get_settings(db, user.id).target_wpm == 200
    with pytest.raises(repo.EmailTakenError):
        repo.create_user(db, "a@example.com", "hash2")
