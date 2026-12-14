# Provider Adapter Contract Design – MarketPlan V1.0

**Phase:** Phase 04 – Physical Database Design & REST API Contract  
**Related Requirements:** `BD-07`, `OQ-13`, `FR-02-01`–`FR-02-06`, `FR-08-02`–`FR-08-05`, `BR-PROV-01`–`BR-PROV-03`, `BR-SYNC-11`, `NFR-10`  
**Status:** Proposed Conceptual Contract (No production Python modules created in Phase 04; live GO! collection remains disabled until `OQ-13` is confirmed)

---

## 1. Design Goals & Isolation Boundaries

1. **Zero Retailer Leakage:** Core domain modules (`catalog`, `pricing`, `shopping`, `categories`) never reference GO!-specific URLs, XML namespaces (`g:`), `site_code`, or `google_product_category` parsing.
2. **Untrusted Input Boundary:** Provider adapters validate HTTP status codes, XML well-formedness, and `https://` URLs, and discard known unreliable fields (such as synthetic random `g:quantity` `[18..68]` from `/feeds/local-inventory.xml`).
3. **Fixture-First Development (`OQ-13`):** The same `SupermarketProvider` protocol is implemented by both `FixtureGoMarketProvider` (reading sanitized fixtures under `research/go_market/fixtures/`) and the future `LiveGoMarketProvider` (gated behind `GO_LIVE_SYNC_AUTHORIZED=True`).

---

## 2. Conceptual Interfaces & Data Contracts (Documentation Only)

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol

AvailabilityStatus = Literal["in_stock", "out_of_stock", "unknown"]

@dataclass(frozen=True)
class ProviderBranch:
    source_branch_id: str          # GO! storeID (e.g., "18")
    source_site_code: str | None   # GO! site_code (e.g., "130")
    name: str                      # "GO! NHA TRANG"
    address: str | None
    region_code: str | None
    business_unit_code: str | None
    open_time: str | None
    close_time: str | None
    latitude: str | None
    longitude: str | None

@dataclass(frozen=True)
class ProviderProduct:
    source_product_id: str         # GO! g:id (e.g., "892001")
    source_name: str               # GO! g:title
    brand_raw: str | None          # GO! g:brand
    barcode: str | None            # GO! g:gtin
    source_category_raw: str | None # GO! g:google_product_category ("4258")
    source_url: str | None         # Validated https:// g:link
    source_image_url: str | None   # Validated https:// g:image_link
    description: str | None        # GO! g:description
    reference_price_vnd: int | None # Parsed integer from g:price ("407000 VND")
    reference_store_code: str | None # GO! g:store_code ("01907506819954310833")
    reference_price_scope: Literal["provider_default_feed", "branch_verified", "unknown"]

@dataclass(frozen=True)
class ProviderAvailability:
    source_product_id: str
    availability: AvailabilityStatus # Derived strictly from local-inventory.xml g:availability
    source_store_code: str | None    # Note: synthetic g:quantity is intentionally excluded

@dataclass(frozen=True)
class ProviderFetchResult:
    provider_code: str
    fetched_at_utc: datetime
    http_status: int | None
    payload_bytes: int | None
    branches: list[ProviderBranch]
    products: list[ProviderProduct]            # Raw (may contain duplicate source_product_id)
    availabilities: list[ProviderAvailability] # Raw (may contain duplicate source_product_id)
    warnings: list[str]

class SupermarketProvider(Protocol):
    @property
    def provider_code(self) -> str: ...
    def check_authorization(self) -> None: ...  # Raises ProviderUnauthorizedAccessError if OQ-13 blocked
    def fetch_branches(self) -> list[ProviderBranch]: ...
    def fetch_catalog(self) -> tuple[list[ProviderProduct], int | None, int | None]: ...
    def fetch_availability(self) -> list[ProviderAvailability]: ...
    def fetch_all(self) -> ProviderFetchResult: ...
```

---

## 3. Error Classification Hierarchy

| Exception Class | Cause | Sync Orchestrator Handling |
| --- | --- | --- |
| `ProviderUnauthorizedAccessError` | `GO_LIVE_SYNC_AUTHORIZED=False` in live mode (`OQ-13`), or remote returned HTTP `401`/`403`/`429` | Abort immediately without retry; map local guard to HTTP `403 SOURCE_USAGE_NOT_AUTHORIZED`; remote `401`/`403`/`429` recorded as `FAILED` in `sync_runs` (`BR-SYNC-11`). |
| `ProviderTransportError` | DNS error, connection refused, HTTPX read timeout, HTTP `5xx` | Abort without DB catalog mutation; mark `sync_runs` `FAILED` (`BR-SYNC-05`). |
| `ProviderInvalidDataError` | Truncated/malformed XML, missing `<channel>` root, forbidden `<!DOCTYPE`/`<!ENTITY`, invalid JSON, empty catalog | Abort without DB catalog mutation; mark `feed_quality='INVALID'`, `execution_status='FAILED'`. |
| `ProviderFieldWarning` (non-fatal) | Unparseable optional field (e.g., invalid URL scheme or non-VND currency) | Set offending field to `None`, append warning string to `ProviderFetchResult.warnings`. |

---

## 4. GO! Vietnam Mapping & Fixture Strategy

### GO! Vietnam Field Mapping (Grounded in Phase 02 Data Dictionary)
- **Branches:** `GET /api/store-get-list-store` -> `message[]`: `storeID -> source_branch_id`, `site_code -> source_site_code`, `name`, `address`, `regionID -> region_code`, `storeBuID -> business_unit_code`, `openTime`, `closeTime`, `latitude`, `longtitude` *(note verified source typo `longtitude`)* `-> longitude`.
- **Catalog:** `GET /shopping-feed.xml` -> `<item>`: `g:id`, `g:title`, `g:brand`, `g:gtin`, `g:google_product_category`, `g:link`, `g:image_link`, `g:description`, `g:price` (strict regex `^(\d+)\s+VND$`), `g:store_code`. **Explicitly ignores** `shopping-feed.xml`'s hardcoded `g:availability` and `g:quantity=99999`.
- **Availability:** `GET /feeds/local-inventory.xml` -> `<item>`: `g:id`, `g:availability` (`in_stock` / `out_of_stock`), `g:store_code`. **Explicitly discards** synthetic random `g:quantity` (`18..68`).

### Fixture-Based Provider Strategy (Development & Testing)
- `FixtureGoMarketProvider` reads from sanitized local fixtures (`research/go_market/fixtures/milk_catalog_sample.json`, `stores_sample.json`, and dedicated synthetic XML test fixtures covering duplicate conflicts, malformed XML, and suspicious 80% drops).
- Allows full Phase 05–06 development, normalization verification, FTS5 testing, and API integration testing with **zero live network requests** to `sieuthi-go.vn`.
