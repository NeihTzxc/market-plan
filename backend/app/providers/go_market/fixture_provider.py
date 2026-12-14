"""Fixture-based GO! Vietnam provider adapter for offline development and testing (BLK-01/OQ-13).

This adapter reads strictly from local JSON or XML fixture files, performs zero
external network requests, preserves duplicate/conflicting records for downstream
deduplication testing, and never represents fixture prices as verified live branch prices.
"""

import json
import re
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.providers.base import (
    AvailabilityStatus,
    ProviderAvailability,
    ProviderBranch,
    ProviderFetchResult,
    ProviderInvalidDataError,
    ProviderProduct,
)

_PRICE_VND_RE = re.compile(r"^(\d+)\s+VND$", re.IGNORECASE)
_GOOGLE_NS = {"g": "http://base.google.com/ns/1.0"}


def _parse_optional_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text if text else None


def _parse_https_url(value: Any, warnings: list[str], field_name: str) -> str | None:
    url = _parse_optional_str(value)
    if url is None:
        return None
    if not url.startswith("https://"):
        warnings.append(f"Ignored non-HTTPS URL in {field_name}.")
        return None
    return url


def _parse_price_vnd(raw_price: Any, warnings: list[str]) -> int | None:
    if raw_price is None:
        return None
    if isinstance(raw_price, bool):
        warnings.append("Ignored boolean price value.")
        return None
    if isinstance(raw_price, int):
        if raw_price < 0:
            warnings.append(f"Ignored negative integer price: {raw_price}.")
            return None
        return raw_price
    if isinstance(raw_price, str):
        stripped = raw_price.strip()
        if not stripped:
            return None
        if stripped.isdigit():
            return int(stripped)
        match = _PRICE_VND_RE.match(stripped)
        if match:
            return int(match.group(1))
    warnings.append(f"Unparseable VND price value: {raw_price!r}.")
    return None


def _parse_availability(value: Any) -> AvailabilityStatus:
    raw = _parse_optional_str(value)
    if raw is None:
        return "unknown"
    lowered = raw.lower()
    if lowered == "in_stock":
        return "in_stock"
    if lowered == "out_of_stock":
        return "out_of_stock"
    return "unknown"


class FixtureGoMarketProvider:
    """Deterministic, network-free GO! Vietnam provider backed by local fixtures."""

    def __init__(
        self,
        *,
        branches_fixture_path: Path,
        catalog_fixture_path: Path,
        availability_fixture_path: Path | None = None,
    ) -> None:
        self._branches_path = Path(branches_fixture_path)
        self._catalog_path = Path(catalog_fixture_path)
        self._availability_path = (
            Path(availability_fixture_path) if availability_fixture_path is not None else None
        )

    @property
    def provider_code(self) -> str:
        return "go_market"

    def check_authorization(self) -> None:
        """Fixture mode is always permitted locally without live network access (OQ-13)."""
        return None

    def _read_text_file(self, path: Path) -> str:
        if not path.exists() or not path.is_file():
            raise ProviderInvalidDataError(f"Fixture file not found: {path}")
        try:
            return path.read_text(encoding="utf-8")
        except OSError as exc:
            raise ProviderInvalidDataError(f"Failed to read fixture file {path}: {exc}") from exc

    def _load_json(self, path: Path) -> tuple[dict[str, Any], int]:
        raw_text = self._read_text_file(path)
        payload_bytes = len(raw_text.encode("utf-8"))
        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise ProviderInvalidDataError(f"Malformed JSON fixture {path}: {exc}") from exc
        if not isinstance(parsed, dict):
            raise ProviderInvalidDataError(
                f"Expected JSON object at root of fixture {path}, got {type(parsed).__name__}."
            )
        return parsed, payload_bytes

    def fetch_branches(self) -> list[ProviderBranch]:
        data, _ = self._load_json(self._branches_path)
        raw_branches = data.get("sample_branches")
        if raw_branches is None:
            raw_branches = data.get("message")
        if raw_branches is None:
            raw_branches = data.get("branches")
        if not isinstance(raw_branches, list):
            raise ProviderInvalidDataError(
                f"Branches fixture {self._branches_path} missing branch list."
            )

        branches: list[ProviderBranch] = []
        for entry in raw_branches:
            if not isinstance(entry, dict):
                raise ProviderInvalidDataError("Branch entry must be a JSON object.")
            branch_id = _parse_optional_str(entry.get("storeID") or entry.get("source_branch_id"))
            name = _parse_optional_str(entry.get("name"))
            if branch_id is None or name is None:
                raise ProviderInvalidDataError(
                    "Branch record missing required storeID or name field."
                )
            branches.append(
                ProviderBranch(
                    source_branch_id=branch_id,
                    source_site_code=_parse_optional_str(
                        entry.get("site_code") or entry.get("source_site_code")
                    ),
                    name=name,
                    address=_parse_optional_str(entry.get("address")),
                    region_code=_parse_optional_str(
                        entry.get("regionID") or entry.get("region_code")
                    ),
                    business_unit_code=_parse_optional_str(
                        entry.get("storeBuID") or entry.get("business_unit_code")
                    ),
                    open_time=_parse_optional_str(entry.get("openTime") or entry.get("open_time")),
                    close_time=_parse_optional_str(
                        entry.get("closeTime") or entry.get("close_time")
                    ),
                    latitude=_parse_optional_str(entry.get("latitude")),
                    longitude=_parse_optional_str(
                        entry.get("longtitude") or entry.get("longitude")
                    ),
                )
            )
        return branches

    def _parse_catalog_xml(
        self, path: Path, warnings: list[str]
    ) -> tuple[list[ProviderProduct], int]:
        raw_text = self._read_text_file(path)
        payload_bytes = len(raw_text.encode("utf-8"))
        if "<!DOCTYPE" in raw_text.upper() or "<!ENTITY" in raw_text.upper():
            raise ProviderInvalidDataError(f"Forbidden XML DTD/ENTITY declaration in {path}.")
        try:
            root = ET.fromstring(raw_text)
        except ET.ParseError as exc:
            raise ProviderInvalidDataError(f"Malformed XML fixture {path}: {exc}") from exc

        channel = root.find("channel")
        if channel is None:
            raise ProviderInvalidDataError(f"XML fixture {path} missing <channel> element.")

        products: list[ProviderProduct] = []
        for item in channel.findall("item"):
            source_id = _parse_optional_str(item.findtext("g:id", namespaces=_GOOGLE_NS))
            title = _parse_optional_str(item.findtext("g:title", namespaces=_GOOGLE_NS))
            if source_id is None or title is None:
                warnings.append("Skipped XML <item> missing g:id or g:title.")
                continue
            products.append(
                ProviderProduct(
                    source_product_id=source_id,
                    source_name=title,
                    brand_raw=_parse_optional_str(item.findtext("g:brand", namespaces=_GOOGLE_NS)),
                    barcode=_parse_optional_str(item.findtext("g:gtin", namespaces=_GOOGLE_NS)),
                    source_category_raw=_parse_optional_str(
                        item.findtext("g:google_product_category", namespaces=_GOOGLE_NS)
                    ),
                    source_url=_parse_https_url(
                        item.findtext("g:link", namespaces=_GOOGLE_NS), warnings, "g:link"
                    ),
                    source_image_url=_parse_https_url(
                        item.findtext("g:image_link", namespaces=_GOOGLE_NS),
                        warnings,
                        "g:image_link",
                    ),
                    description=_parse_optional_str(
                        item.findtext("g:description", namespaces=_GOOGLE_NS)
                    ),
                    reference_price_vnd=_parse_price_vnd(
                        item.findtext("g:price", namespaces=_GOOGLE_NS), warnings
                    ),
                    reference_store_code=_parse_optional_str(
                        item.findtext("g:store_code", namespaces=_GOOGLE_NS)
                    ),
                    reference_price_scope="provider_default_feed",
                )
            )
        return products, payload_bytes

    def _parse_catalog_json(
        self, path: Path, warnings: list[str]
    ) -> tuple[list[ProviderProduct], int]:
        data, payload_bytes = self._load_json(path)
        raw_products = data.get("products")
        if not isinstance(raw_products, list):
            raise ProviderInvalidDataError(f"Catalog fixture {path} missing 'products' list.")

        products: list[ProviderProduct] = []
        for entry in raw_products:
            if not isinstance(entry, dict):
                raise ProviderInvalidDataError("Product entry must be a JSON object.")
            source_id = _parse_optional_str(entry.get("id") or entry.get("source_product_id"))
            title = _parse_optional_str(entry.get("title") or entry.get("source_name"))
            if source_id is None or title is None:
                warnings.append("Skipped JSON product entry missing id or title.")
                continue

            raw_price = entry.get("price")
            if raw_price is None:
                raw_price = entry.get("price_raw")

            products.append(
                ProviderProduct(
                    source_product_id=source_id,
                    source_name=title,
                    brand_raw=_parse_optional_str(entry.get("brand") or entry.get("brand_raw")),
                    barcode=_parse_optional_str(entry.get("gtin") or entry.get("barcode")),
                    source_category_raw=_parse_optional_str(
                        entry.get("google_product_category") or entry.get("source_category_raw")
                    ),
                    source_url=_parse_https_url(
                        entry.get("link") or entry.get("source_url"), warnings, "link"
                    ),
                    source_image_url=_parse_https_url(
                        entry.get("image_link") or entry.get("source_image_url"),
                        warnings,
                        "image_link",
                    ),
                    description=_parse_optional_str(entry.get("description")),
                    reference_price_vnd=_parse_price_vnd(raw_price, warnings),
                    reference_store_code=_parse_optional_str(
                        entry.get("store_code") or entry.get("reference_store_code")
                    ),
                    reference_price_scope="provider_default_feed",
                )
            )
        return products, payload_bytes

    def fetch_catalog(self) -> tuple[list[ProviderProduct], int | None, int | None]:
        warnings: list[str] = []
        if self._catalog_path.suffix.lower() == ".xml":
            products, payload_bytes = self._parse_catalog_xml(self._catalog_path, warnings)
        else:
            products, payload_bytes = self._parse_catalog_json(self._catalog_path, warnings)
        return products, None, payload_bytes

    def fetch_availability(self) -> list[ProviderAvailability]:
        target_path = self._availability_path or self._catalog_path
        if target_path.suffix.lower() == ".xml":
            raw_text = self._read_text_file(target_path)
            if "<!DOCTYPE" in raw_text.upper() or "<!ENTITY" in raw_text.upper():
                raise ProviderInvalidDataError(
                    f"Forbidden XML DTD/ENTITY declaration in {target_path}."
                )
            try:
                root = ET.fromstring(raw_text)
            except ET.ParseError as exc:
                raise ProviderInvalidDataError(
                    f"Malformed XML availability fixture {target_path}: {exc}"
                ) from exc
            channel = root.find("channel")
            if channel is None:
                raise ProviderInvalidDataError(
                    f"XML availability fixture {target_path} missing <channel>."
                )
            result: list[ProviderAvailability] = []
            for item in channel.findall("item"):
                source_id = _parse_optional_str(item.findtext("g:id", namespaces=_GOOGLE_NS))
                if source_id is None:
                    continue
                result.append(
                    ProviderAvailability(
                        source_product_id=source_id,
                        availability=_parse_availability(
                            item.findtext("g:availability", namespaces=_GOOGLE_NS)
                        ),
                        source_store_code=_parse_optional_str(
                            item.findtext("g:store_code", namespaces=_GOOGLE_NS)
                        ),
                    )
                )
            return result

        data, _ = self._load_json(target_path)
        raw_items = data.get("availabilities")
        if raw_items is None:
            raw_items = data.get("products")
        if not isinstance(raw_items, list):
            raise ProviderInvalidDataError(
                f"Availability fixture {target_path} missing records list."
            )

        availabilities: list[ProviderAvailability] = []
        for entry in raw_items:
            if not isinstance(entry, dict):
                raise ProviderInvalidDataError("Availability entry must be a JSON object.")
            source_id = _parse_optional_str(entry.get("id") or entry.get("source_product_id"))
            if source_id is None:
                continue
            avail_raw = entry.get("availability_local_inventory")
            if avail_raw is None:
                avail_raw = entry.get("availability")
            availabilities.append(
                ProviderAvailability(
                    source_product_id=source_id,
                    availability=_parse_availability(avail_raw),
                    source_store_code=_parse_optional_str(
                        entry.get("store_code") or entry.get("source_store_code")
                    ),
                )
            )
        return availabilities

    def fetch_all(self) -> ProviderFetchResult:
        self.check_authorization()
        warnings: list[str] = []
        branches = self.fetch_branches()
        if self._catalog_path.suffix.lower() == ".xml":
            products, payload_bytes = self._parse_catalog_xml(self._catalog_path, warnings)
        else:
            products, payload_bytes = self._parse_catalog_json(self._catalog_path, warnings)
        availabilities = self.fetch_availability()

        return ProviderFetchResult(
            provider_code=self.provider_code,
            fetched_at_utc=datetime.now(UTC),
            http_status=None,
            payload_bytes=payload_bytes,
            branches=branches,
            products=products,
            availabilities=availabilities,
            warnings=warnings,
        )
