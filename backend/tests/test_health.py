from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import Settings
from app.database.session import (
    check_database_connection,
    check_sqlite_fts5,
    create_database_engine,
)
from app.main import app


def test_health_endpoint() -> None:
    """GET /api/v1/health should return HTTP 200 and service metadata."""
    with TestClient(app) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "market-plan",
        "version": "0.1.0",
    }


def test_sqlite_pragmas_and_fts5_support(tmp_path: Path) -> None:
    """SQLite engine should enforce foreign keys, WAL mode, busy timeout, and support FTS5."""
    db_file = tmp_path / "test_marketplan.db"
    test_settings = Settings(database_url=f"sqlite:///{db_file}")
    test_engine = create_database_engine(test_settings)

    try:
        assert check_database_connection(test_engine) is True
        assert check_sqlite_fts5(test_engine) is True

        with test_engine.connect() as connection:
            foreign_keys = connection.execute(text("PRAGMA foreign_keys")).scalar_one()
            busy_timeout = connection.execute(text("PRAGMA busy_timeout")).scalar_one()
            journal_mode = connection.execute(text("PRAGMA journal_mode")).scalar_one()

        assert foreign_keys == 1
        assert busy_timeout == test_settings.sqlite_busy_timeout_ms
        assert str(journal_mode).lower() == "wal"
    finally:
        test_engine.dispose()
