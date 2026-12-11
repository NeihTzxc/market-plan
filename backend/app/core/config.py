import json
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def _resolve_project_root() -> Path:
    """Resolve repository root in local dev or /app inside containers."""
    backend_dir = Path(__file__).resolve().parents[2]
    if backend_dir.name == "backend":
        return backend_dir.parent
    return backend_dir


PROJECT_ROOT = _resolve_project_root()


class Settings(BaseSettings):
    """Application configuration loaded from environment variables and root .env."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "MarketPlan"
    app_service_name: str = "market-plan"
    app_version: str = "0.1.0"
    app_env: str = "development"
    app_debug: bool = True

    api_v1_prefix: str = "/api/v1"

    backend_host: str = "0.0.0.0"
    backend_port: int = 8000

    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080,http://127.0.0.1:8080"
    )

    database_url: str = "sqlite:///./data/marketplan.db"
    sqlite_busy_timeout_ms: int = 5000

    log_level: str = "INFO"

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated or JSON-array CORS origins."""
        raw = self.cors_origins.strip()
        if not raw:
            return []
        if raw.startswith("["):
            parsed = json.loads(raw)
            return [str(origin).strip() for origin in parsed if str(origin).strip()]
        return [origin.strip() for origin in raw.split(",") if origin.strip()]

    @property
    def resolved_database_url(self) -> str:
        """Resolve relative SQLite paths from the project root so local and Docker runs match."""
        sqlite_prefix = "sqlite:///"
        if not self.database_url.startswith(sqlite_prefix):
            return self.database_url

        db_target = self.database_url[len(sqlite_prefix) :]
        if not db_target or db_target == ":memory:" or db_target.startswith("/"):
            return self.database_url

        resolved_path = (PROJECT_ROOT / db_target).resolve()
        return f"sqlite:///{resolved_path}"

    @property
    def sqlite_database_path(self) -> Path | None:
        """Return the filesystem path for file-backed SQLite databases, else None."""
        resolved = self.resolved_database_url
        sqlite_prefix = "sqlite:///"
        if not resolved.startswith(sqlite_prefix):
            return None

        db_target = resolved[len(sqlite_prefix) :]
        if not db_target or db_target == ":memory:":
            return None

        return Path(db_target)


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()


settings = get_settings()
