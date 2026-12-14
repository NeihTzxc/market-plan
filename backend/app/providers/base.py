"""Provider adapter contract, canonical DTOs, and typed error hierarchy (BD-07, BLK-01)."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol, runtime_checkable

AvailabilityStatus = Literal["in_stock", "out_of_stock", "unknown"]
PriceScope = Literal["provider_default_feed", "branch_verified", "unknown"]


class ProviderError(Exception):
    """Base error raised by supermarket provider adapters."""


class ProviderUnauthorizedAccessError(ProviderError):
    """Raised when live source usage is unauthorized (BLK-01) or remote returns 401/403/429."""


class ProviderTransportError(ProviderError):
    """Raised on network or transport failure."""


class ProviderInvalidDataError(ProviderError):
    """Raised when a source fixture or feed is missing, malformed, or structurally invalid."""


@dataclass(frozen=True)
class ProviderBranch:
    """Provider-scoped supermarket branch DTO."""

    source_branch_id: str
    source_site_code: str | None
    name: str
    address: str | None
    region_code: str | None
    business_unit_code: str | None
    open_time: str | None
    close_time: str | None
    latitude: str | None
    longitude: str | None


@dataclass(frozen=True)
class ProviderProduct:
    """Raw provider-scoped product DTO preserving source identity and unverified price scope."""

    source_product_id: str
    source_name: str
    brand_raw: str | None
    barcode: str | None
    source_category_raw: str | None
    source_url: str | None
    source_image_url: str | None
    description: str | None
    reference_price_vnd: int | None
    reference_store_code: str | None
    reference_price_scope: PriceScope


@dataclass(frozen=True)
class ProviderAvailability:
    """Provider-scoped reference availability DTO (excludes synthetic stock counts)."""

    source_product_id: str
    availability: AvailabilityStatus
    source_store_code: str | None


@dataclass(frozen=True)
class ProviderFetchResult:
    """Complete raw payload returned by a provider adapter for downstream sync processing."""

    provider_code: str
    fetched_at_utc: datetime
    http_status: int | None
    payload_bytes: int | None
    branches: list[ProviderBranch]
    products: list[ProviderProduct]
    availabilities: list[ProviderAvailability]
    warnings: list[str]


@runtime_checkable
class SupermarketProvider(Protocol):
    """Minimal provider adapter contract isolating retailer-specific formats from core domain."""

    @property
    def provider_code(self) -> str:
        """Stable internal code identifying the supermarket provider (e.g., 'go_market')."""
        ...

    def check_authorization(self) -> None:
        """Verify source usage authorization before fetching data."""
        ...

    def fetch_branches(self) -> list[ProviderBranch]:
        """Load branch records from the provider source."""
        ...

    def fetch_catalog(self) -> tuple[list[ProviderProduct], int | None, int | None]:
        """Load raw product records (preserving duplicates), HTTP status, and payload size."""
        ...

    def fetch_availability(self) -> list[ProviderAvailability]:
        """Load raw reference availability records."""
        ...

    def fetch_all(self) -> ProviderFetchResult:
        """Fetch branches, catalog, and availability into a unified ProviderFetchResult."""
        ...
