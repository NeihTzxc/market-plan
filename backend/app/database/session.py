from collections.abc import Generator
from typing import Any

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, settings


def ensure_sqlite_directory(app_settings: Settings = settings) -> None:
    """Create the parent directory for a file-backed SQLite database if needed."""
    db_path = app_settings.sqlite_database_path
    if db_path is not None:
        db_path.parent.mkdir(parents=True, exist_ok=True)


def create_database_engine(app_settings: Settings = settings) -> Engine:
    """Create and configure the SQLAlchemy engine."""
    ensure_sqlite_directory(app_settings)

    database_url = app_settings.resolved_database_url
    is_sqlite = database_url.startswith("sqlite:")
    is_memory_sqlite = ":memory:" in database_url

    connect_args: dict[str, Any] = {}
    if is_sqlite:
        connect_args["check_same_thread"] = False
        connect_args["timeout"] = max(1, app_settings.sqlite_busy_timeout_ms // 1000)

    db_engine = create_engine(
        database_url,
        connect_args=connect_args,
        future=True,
    )

    if is_sqlite:

        @event.listens_for(db_engine, "connect")
        def _configure_sqlite_connection(dbapi_connection: Any, _connection_record: Any) -> None:
            cursor = dbapi_connection.cursor()
            try:
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.execute(f"PRAGMA busy_timeout={app_settings.sqlite_busy_timeout_ms}")
                if not is_memory_sqlite:
                    cursor.execute("PRAGMA journal_mode=WAL")
            finally:
                cursor.close()

    return db_engine


engine = create_database_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connection(db_engine: Engine = engine) -> bool:
    """Verify the database accepts connections and executes queries."""
    with db_engine.connect() as connection:
        result = connection.execute(text("SELECT 1")).scalar_one()
    return result == 1


def check_sqlite_fts5(db_engine: Engine = engine) -> bool:
    """Verify that the SQLite runtime supports the FTS5 extension."""
    with db_engine.connect() as connection:
        options = {row[0] for row in connection.execute(text("PRAGMA compile_options")).fetchall()}
        return "ENABLE_FTS5" in options
