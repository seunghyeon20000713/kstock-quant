from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
import pytest
from sqlalchemy import Column, Integer, MetaData, Table, create_engine, inspect, text

import migration_bootstrap
from models import Base, Stock


BACKEND_DIR = Path(__file__).resolve().parents[1]
HEAD_REVISION = "20260909_0003"


def alembic_config(database_url: str) -> Config:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    # This test-owned URL takes precedence over DATABASE_URL set by conftest.
    config.set_main_option("sqlalchemy.url", database_url)
    return config


def test_empty_database_runs_initial_upgrade_without_stamp(tmp_path, monkeypatch):
    database_url = f"sqlite+pysqlite:///{tmp_path / 'migrations.db'}"
    stamp_calls = []
    original_stamp = migration_bootstrap.command.stamp

    def record_stamp(*args, **kwargs):
        stamp_calls.append((args, kwargs))
        return original_stamp(*args, **kwargs)

    monkeypatch.setattr(migration_bootstrap.command, "stamp", record_stamp)
    result = migration_bootstrap.upgrade_with_safe_baseline(alembic_config(database_url))

    engine = create_engine(database_url)
    try:
        assert result == "initialized"
        assert stamp_calls == []
        table_names = set(inspect(engine).get_table_names())
        assert set(Base.metadata.tables) <= table_names
        with engine.connect() as connection:
            assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == HEAD_REVISION
            migration_context = MigrationContext.configure(connection)
            assert compare_metadata(migration_context, Base.metadata) == []
    finally:
        engine.dispose()


def test_compatible_existing_database_is_stamped_then_preserves_rows(tmp_path):
    database_url = f"sqlite+pysqlite:///{tmp_path / 'existing-schema.db'}"
    engine = create_engine(database_url)
    try:
        # Simulate the pre-email-auth schema that a legacy deployment has.
        command.upgrade(alembic_config(database_url), "20260909_0001")
        with engine.begin() as connection:
            connection.execute(text("DROP TABLE alembic_version"))
        with engine.begin() as connection:
            connection.execute(
                Stock.__table__.insert().values(
                    stock_code="005930",
                    corp_code="00126380",
                    company="테스트 기업",
                    market="KOSPI",
                )
            )

        result = migration_bootstrap.upgrade_with_safe_baseline(alembic_config(database_url))

        with engine.connect() as connection:
            assert result == "stamped_and_upgraded"
            assert connection.execute(text("SELECT COUNT(*) FROM stocks")).scalar_one() == 1
            assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == HEAD_REVISION
    finally:
        engine.dispose()


def test_incompatible_existing_database_stops_before_stamp(tmp_path):
    database_url = f"sqlite+pysqlite:///{tmp_path / 'incompatible-schema.db'}"
    engine = create_engine(database_url)
    try:
        metadata = MetaData()
        Table("users", metadata, Column("id", Integer, primary_key=True))
        metadata.create_all(engine)

        with pytest.raises(migration_bootstrap.LegacySchemaMismatchError, match="필수 표 누락"):
            migration_bootstrap.upgrade_with_safe_baseline(alembic_config(database_url))

        assert "alembic_version" not in inspect(engine).get_table_names()
    finally:
        engine.dispose()


def test_existing_alembic_revision_uses_normal_upgrade_without_stamping(tmp_path, monkeypatch):
    database_url = f"sqlite+pysqlite:///{tmp_path / 'already-versioned.db'}"
    config = alembic_config(database_url)
    command.upgrade(config, "head")

    def fail_if_stamped(*args, **kwargs):
        pytest.fail("versioned database must not be stamped again")

    monkeypatch.setattr(migration_bootstrap.command, "stamp", fail_if_stamped)
    assert migration_bootstrap.upgrade_with_safe_baseline(config) == "upgraded"
