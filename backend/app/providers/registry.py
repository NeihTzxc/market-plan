"""Minimal explicit provider registry (BD-07, BLK-01/OQ-13).

Only the fixture-based GO! Vietnam provider is registered in Phase 05.
Live HTTP providers remain disabled until source usage permission (BLK-01) is confirmed.
"""

from pathlib import Path

from app.core.config import PROJECT_ROOT
from app.providers.base import SupermarketProvider
from app.providers.go_market.fixture_provider import FixtureGoMarketProvider

DEFAULT_FIXTURES_DIR = PROJECT_ROOT / "research" / "go_market" / "fixtures"


def get_provider(
    provider_code: str,
    *,
    branches_fixture_path: Path | None = None,
    catalog_fixture_path: Path | None = None,
    availability_fixture_path: Path | None = None,
) -> SupermarketProvider:
    """Return the explicitly registered provider adapter for the given code."""
    if provider_code == "go_market":
        return FixtureGoMarketProvider(
            branches_fixture_path=branches_fixture_path
            or (DEFAULT_FIXTURES_DIR / "stores_sample.json"),
            catalog_fixture_path=catalog_fixture_path
            or (DEFAULT_FIXTURES_DIR / "milk_catalog_sample.json"),
            availability_fixture_path=availability_fixture_path,
        )
    raise ValueError(f"Unsupported provider_code: {provider_code!r}")


def list_registered_provider_codes() -> tuple[str, ...]:
    """Return explicitly registered provider codes."""
    return ("go_market",)
