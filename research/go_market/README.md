# GO! Vietnam Data Source Research & Proof of Concept

Isolated Phase 02 research workspace for investigating public data interfaces on `https://sieuthi-go.vn/` (GO! Vietnam / Central Retail).

> This directory is strictly for Phase 02 research and proof-of-concept validation. None of this code is imported by `backend/app/` or `frontend/src/`.

## Directory Layout

```text
research/go_market/
├── README.md                              # Usage instructions and manual browser steps
├── probe.py                               # Conservative HTTPX probe + rule-based packaging extractor
├── fixtures/
│   ├── robots.txt                         # Verbatim robots.txt snapshot
│   ├── stores_sample.json                 # Sanitized branch sample from /api/store-get-list-store (incl. GO! Nha Trang)
│   ├── sitemap_categories.xml             # Public 28-category sitemap
│   ├── category_milk_page1_sample.json    # Sample JSON-LD items from static milk category directory
│   └── milk_catalog_sample.json           # 110 real GO! milk/dairy/edge-case items from public XML feeds
└── reports/
    ├── probe_summary.json                 # HTTP statuses and item counts from the live probe
    ├── milk_search_comparison.json        # Evaluation of the 8 Vietnamese milk queries across 11,992 unique items
    └── packaging_extraction_report.json   # Rule-based packaging extraction results on 110 real samples
```

## Running the Probe

Uses the existing `backend/` Python 3.12 + `httpx` environment (no extra dependencies).

### Offline Mode (Recommended — Zero Network Requests)

Re-runs the rule-based packaging extraction experiment against the saved fixtures:

```bash
cd backend && uv run python ../research/go_market/probe.py --offline
```

### Live Mode (Conservative Public Fetch)

Fetches small representative snapshots exclusively from unauthenticated, unsigned public interfaces (`/robots.txt`, `/api/store-get-list-store`, `/sitemap/categories.xml`, `/bang-san-pham/categories/sua-cac-loai/products-sua-cac-loai-1.html`, `/shopping-feed.xml`, `/feeds/local-inventory.xml`) with a 1.5-second delay between requests. Stops immediately on HTTP `401`, `403`, or `429`.

```bash
cd backend && uv run python ../research/go_market/probe.py --live
```

## Manual Browser Inspection Steps (For Blocked / Gated Endpoints)

The following live frontend API endpoints returned HTTP `401` / `403` when accessed without an interactive browser guest session + client signature and were **not** bypassed programmatically:

- `POST /api/search` (`401 Auth.Unauthorized`)
- `POST /api/get-categories` (`403 api client not found`)
- `POST /api/order2_listProduct` (`403 api client not found`)
- `GET /api/order2-productDetailWeb` (`403 api client not found`)

To inspect live GO! search behavior and verify branch-specific pricing between **GO! Nha Trang (`site_code=130`, `storeID=18`)** and **GO! An Lạc (`site_code=102`, `storeID=21`)** directly in a standard web browser:

1. Open `https://sieuthi-go.vn/` in Chrome/Firefox and open **DevTools -> Network -> Fetch/XHR**.
2. Select **GO! Nha Trang** in the store picker on the header. Observe the outgoing request to `/api/save-store` (or store state update) and `/api/get-categories` to inspect nested child categories and `site_code=130`.
3. Search each of the 8 Vietnamese milk queries (`sữa`, `sữa tươi`, `sữa tươi thùng`, `thùng sữa`, `sữa tươi không đường`, `sữa tươi 180ml`, `thùng sữa Vinamilk`, `thùng sữa TH true MILK`), plus diacritic-stripped variants (`sua tuoi thung`, `thung sua`), and inspect the JSON response of `/api/search` and `/api/order2_listProduct`.
4. Open a milk carton product (e.g., `Thùng 12 lốc 4 sữa tươi tiệt trùng Dalatmilk ít đường 180ml`, product ID `892001`) while **GO! Nha Trang** is selected. Record `price`, `promotion_price`, `member_price`, and `status` from `/api/order2-productDetailWeb`.
5. Switch the selected store to **GO! An Lạc** (`site_code=102`) and reload the same product to compare whether `price`, `promotion_price`, and availability differ between branches.
