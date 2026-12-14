# ADR-011: Source Data Usage Authorization Guard & Fixture-First Provider Mode

- **ID:** `ADR-011`
- **Status:** **Accepted** *(implements Approved `OQ-13` / `BLK-01`)*
- **Related Requirements:** `OQ-13`, `FR-03-03`, `FR-08-01`, `BR-SYNC-11`

## Context
Phase 02 confirmed that although `sieuthi-go.vn/robots.txt` allows `/`, GO! Vietnam Terms of Service Section 12 asserts IP ownership over text and images. `OQ-13` mandates that production live synchronization remains disabled until source data usage permission is confirmed, and remote product images must not be assumed permitted.

## Considered Alternatives
1. **Documentation-only reminder:** Easy to accidentally trigger live HTTP requests during development or deployment.
2. **Hard-coded runtime configuration guard + fixture-first default + image display default off *(Proposed)*:** Enforces `OQ-13` in code and API contract.

## Proposed Decision
- Default `SYNC_PROVIDER_MODE = "fixture"` and `GO_LIVE_SYNC_AUTHORIZED = False` in `Settings`.
- Require `SupermarketProvider.check_authorization()` before acquiring a sync lock or issuing any outbound HTTP request; in `"live"` mode when `GO_LIVE_SYNC_AUTHORIZED` is `False`, fail fast with HTTP `403 Forbidden` (`SOURCE_USAGE_NOT_AUTHORIZED`).
- Default `app_settings.show_remote_images = 0` (`false`) so the UI renders clean category placeholder icons until the Product Owner explicitly confirms image usage and enables the toggle.

## Rationale
Prevents accidental unauthorized live scraping or remote image loading while enabling full Phase 05–06 development and automated testing against sanitized local fixtures.

## Consequences
- Enabling live GO! synchronization in production requires an explicit environment configuration change (`SYNC_PROVIDER_MODE=live`, `GO_LIVE_SYNC_AUTHORIZED=true`) after Product Owner compliance clearance (`BLK-01`).
