"""Provider adapter contract and FixtureGoMarketProvider tests (BLK-01/OQ-13)."""

from pathlib import Path

import pytest

from app.providers.base import ProviderInvalidDataError, SupermarketProvider
from app.providers.go_market import FixtureGoMarketProvider
from app.providers.registry import get_provider, list_registered_provider_codes

SYNTHETIC_DIR = Path(__file__).resolve().parent / "fixtures" / "go_market"


def test_registry_and_protocol_conformance() -> None:
    assert list_registered_provider_codes() == ("go_market",)
    provider = get_provider(
        "go_market",
        branches_fixture_path=SYNTHETIC_DIR / "branches_synthetic.json",
        catalog_fixture_path=SYNTHETIC_DIR / "catalog_scenarios.json",
    )
    assert isinstance(provider, SupermarketProvider)
    assert provider.provider_code == "go_market"

    with pytest.raises(ValueError, match="Unsupported provider_code"):
        get_provider("unsupported_retailer")


def test_fixture_provider_loads_branches_products_duplicates_and_missing_fields() -> None:
    provider = FixtureGoMarketProvider(
        branches_fixture_path=SYNTHETIC_DIR / "branches_synthetic.json",
        catalog_fixture_path=SYNTHETIC_DIR / "catalog_scenarios.json",
    )

    result = provider.fetch_all()
    assert result.provider_code == "go_market"
    assert result.http_status is None
    assert result.payload_bytes is not None and result.payload_bytes > 0

    # Branches
    assert len(result.branches) == 2
    nha_trang = result.branches[0]
    assert nha_trang.source_branch_id == "18"
    assert nha_trang.source_site_code == "130"
    assert nha_trang.name == "GO! NHA TRANG"
    assert nha_trang.longitude == "109.17026"

    # Products: all 7 rows preserved (including duplicates & conflicting duplicate prices)
    assert len(result.products) == 7
    assert all(p.reference_price_scope == "provider_default_feed" for p in result.products)

    # Missing optional fields preserved as None (never fabricated as 0 or empty string)
    missing_fields_item = next(p for p in result.products if p.source_product_id == "900001")
    assert missing_fields_item.brand_raw is None
    assert missing_fields_item.barcode is None
    assert missing_fields_item.reference_price_vnd is None
    assert missing_fields_item.source_url is None

    # Identical duplicate ID preserved for Phase 06 deduplication
    dup_identical = [p for p in result.products if p.source_product_id == "900002"]
    assert len(dup_identical) == 2
    assert [p.reference_price_vnd for p in dup_identical] == [412000, 412000]

    # Conflicting duplicate prices preserved untouched for Phase 06 conflict resolution
    dup_conflict = [p for p in result.products if p.source_product_id == "900003"]
    assert len(dup_conflict) == 2
    assert [p.reference_price_vnd for p in dup_conflict] == [483000, 489000]

    # Unknown availability handled cleanly
    avail_900001 = next(a for a in result.availabilities if a.source_product_id == "900001")
    assert avail_900001.availability == "unknown"


def test_fixture_provider_handles_empty_suspicious_and_malformed_fixtures() -> None:
    # Empty feed returns empty list cleanly
    empty_provider = FixtureGoMarketProvider(
        branches_fixture_path=SYNTHETIC_DIR / "branches_synthetic.json",
        catalog_fixture_path=SYNTHETIC_DIR / "catalog_empty.json",
    )
    products, http_status, _ = empty_provider.fetch_catalog()
    assert products == []
    assert http_status is None

    # Suspiciously small feed loads deterministically without dropping records
    suspicious_provider = FixtureGoMarketProvider(
        branches_fixture_path=SYNTHETIC_DIR / "branches_synthetic.json",
        catalog_fixture_path=SYNTHETIC_DIR / "catalog_suspicious.json",
    )
    s_products, _, _ = suspicious_provider.fetch_catalog()
    assert len(s_products) == 1
    assert s_products[0].source_product_id == "892001"

    # Malformed JSON raises ProviderInvalidDataError
    bad_json_provider = FixtureGoMarketProvider(
        branches_fixture_path=SYNTHETIC_DIR / "branches_synthetic.json",
        catalog_fixture_path=SYNTHETIC_DIR / "catalog_malformed.json",
    )
    with pytest.raises(ProviderInvalidDataError, match="Malformed JSON"):
        bad_json_provider.fetch_catalog()

    # Malformed XML raises ProviderInvalidDataError
    bad_xml_provider = FixtureGoMarketProvider(
        branches_fixture_path=SYNTHETIC_DIR / "branches_synthetic.json",
        catalog_fixture_path=SYNTHETIC_DIR / "feed_malformed.xml",
    )
    with pytest.raises(ProviderInvalidDataError, match="Malformed XML"):
        bad_xml_provider.fetch_catalog()

    # Missing file raises ProviderInvalidDataError
    missing_provider = FixtureGoMarketProvider(
        branches_fixture_path=SYNTHETIC_DIR / "does_not_exist.json",
        catalog_fixture_path=SYNTHETIC_DIR / "catalog_scenarios.json",
    )
    with pytest.raises(ProviderInvalidDataError, match="not found"):
        missing_provider.fetch_branches()


def test_fixture_provider_is_deterministic_across_repeated_calls() -> None:
    provider = FixtureGoMarketProvider(
        branches_fixture_path=SYNTHETIC_DIR / "branches_synthetic.json",
        catalog_fixture_path=SYNTHETIC_DIR / "catalog_scenarios.json",
    )
    first = provider.fetch_all()
    second = provider.fetch_all()
    assert first.branches == second.branches
    assert first.products == second.products
    assert first.availabilities == second.availabilities
