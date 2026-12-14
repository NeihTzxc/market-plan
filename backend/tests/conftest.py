"""Shared Pytest fixtures using strictly disposable temporary SQLite databases."""

from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import PROJECT_ROOT, Settings
from app.database.session import create_database_engine


def run_alembic_command(db_url: str, action: str, target: str = "head") -> None:
    """Execute an Alembic upgrade or downgrade against a disposable database URL."""
    alembic_ini = PROJECT_ROOT / "backend" / "alembic.ini"
    cfg = Config(str(alembic_ini))
    cfg.set_main_option("script_location", str(PROJECT_ROOT / "backend" / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    # Override settings.resolved_database_url used inside migrations/env.py via monkeypatch-free env
    import app.core.config as config_mod

    original_url = config_mod.settings.database_url
    config_mod.settings.database_url = db_url
    try:
        if action == "upgrade":
            command.upgrade(cfg, target)
        elif action == "downgrade":
            command.downgrade(cfg, target)
        else:
            raise ValueError(f"Unsupported Alembic action: {action}")
    finally:
        config_mod.settings.database_url = original_url


@pytest.fixture()
def migrated_engine(tmp_path: Path) -> Generator[Engine, None, None]:
    """Provide a disposable file-backed SQLite engine migrated to Alembic head."""
    db_file = tmp_path / "test_marketplan.db"
    db_url = f"sqlite:///{db_file}"
    run_alembic_command(db_url, "upgrade", "head")

    test_settings = Settings(database_url=db_url)
    engine = create_database_engine(test_settings)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def db_session(migrated_engine: Engine) -> Generator[Session, None, None]:
    """Provide an isolated SQLAlchemy session against the migrated disposable DB."""
    factory = sessionmaker(
        bind=migrated_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    with factory() as session:
        yield session
