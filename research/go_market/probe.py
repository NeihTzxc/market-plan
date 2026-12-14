"""GO! Vietnam (sieuthi-go.vn) Research & Proof-of-Concept Probe.

Isolated Phase 02 research script using Python stdlib + HTTPX.
Retrieves small representative samples exclusively from permitted, unauthenticated
public interfaces on https://sieuthi-go.vn/, saves sanitized fixtures, runs the
milk carton discovery comparison, and executes the rule-based packaging extraction
experiment.

Usage:
    # Live probe (conservative request frequency; stops on 401/403/429):
    cd backend && uv run python ../research/go_market/probe.py --live

    # Offline analysis using saved fixtures (zero network calls):
    cd backend && uv run python ../research/go_market/probe.py --offline
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import unicodedata
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

BASE_URL = "https://sieuthi-go.vn"
USER_AGENT = "MarketPlanResearch/0.1 (Personal Shopping Planner Phase 02 Research)"
REQUEST_DELAY_SECONDS = 1.5
REQUEST_TIMEOUT_SECONDS = 45.0
GOOGLE_NS = {"g": "http://base.google.com/ns/1.0"}

RESEARCH_DIR = Path(__file__).resolve().parent
FIXTURES_DIR = RESEARCH_DIR / "fixtures"
REPORTS_DIR = RESEARCH_DIR / "reports"

MILK_SEARCH_QUERIES: tuple[str, ...] = (
    "sữa",
    "sữa tươi",
    "sữa tươi thùng",
    "thùng sữa",
    "sữa tươi không đường",
    "sữa tươi 180ml",
    "thùng sữa Vinamilk",
    "thùng sữa TH true MILK",
)

# Container words that unambiguously identify single-unit package types when
# not preceded by a multi-unit outer container ("thùng", "lốc", "lô", "vỉ").
SINGLE_CONTAINER_MAP: dict[str, str] = {
    "hộp": "box",
    "bịch": "pouch",
    "túi": "pouch",
    "gói": "bag",
    "chai": "bottle",
    "lon": "can",
    "hũ": "jar",
    "lọ": "jar",
    "ly": "cup",
    "vỉ": "pack",
    "lốc": "pack",
    "lô": "pack",
}


@dataclass(frozen=True)
class PackagingExtraction:
    """Result of rule-based packaging attribute extraction from a product title."""

    product_name: str
    package_type: str  # carton | pack | box | pouch | bottle | can | jar | bag | cup | unknown
    package_quantity: int | None
    unit_volume_ml: float | None
    unit_weight_g: float | None
    total_volume_ml: float | None
    total_weight_g: float | None
    confidence: str  # high | medium | ambiguous
    notes: str


def fold_vietnamese(text: str) -> str:
    """Fold Vietnamese diacritics to lowercase ASCII for search comparison."""
    text = text.replace("đ", "d").replace("Đ", "D")
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch)).lower()


def _parse_number(raw: str) -> float:
    return float(raw.replace(",", "."))


def _extract_measure(text: str) -> tuple[float | None, float | None, str | None]:
    """Extract a single volume (ml) or weight (g) measurement from text.

    Returns (volume_ml, weight_g, matched_token).
    Returns (None, None, None) if ambiguous (e.g., weight range like '400-500g')
    or not found.
    """
    # Reject ranges like "400-500g" or "1-1.2kg" as ambiguous single measures.
    if re.search(r"\d+(?:[.,]\d+)?\s*-\s*\d+(?:[.,]\d+)?\s*(?:ml|lít|lit|l|kg|g|gr)\b", text, re.I):
        return None, None, None

    matches = list(
        re.finditer(
            r"(?<!\d)(\d+(?:[.,]\d+)?)\s*(ml|lít|lit|l|kg|g|gr)(?![a-zA-ZÀ-ỹ0-9])",
            text,
            re.IGNORECASE,
        )
    )
    if not matches:
        return None, None, None

    # Use the last unit measure if multiple appear? Only if identical or unambiguous.
    # If multiple distinct measures appear (e.g., "180ml + 110ml"), treat as ambiguous.
    parsed: list[tuple[str, float, str]] = []
    for m in matches:
        val = _parse_number(m.group(1))
        unit = m.group(2).lower()
        if unit == "ml":
            parsed.append(("vol", val, m.group(0)))
        elif unit in ("l", "lít", "lit"):
            parsed.append(("vol", round(val * 1000.0, 2), m.group(0)))
        elif unit in ("g", "gr"):
            parsed.append(("wt", val, m.group(0)))
        elif unit == "kg":
            parsed.append(("wt", round(val * 1000.0, 2), m.group(0)))

    distinct = {(kind, val) for kind, val, _ in parsed}
    if len(distinct) != 1:
        return None, None, None

    kind, val, token = parsed[0]
    if kind == "vol":
        return val, None, token
    return None, val, token


def extract_packaging(product_name: str) -> PackagingExtraction:
    """Rule-based Vietnamese packaging extractor.

    Follows conservative extraction rules: when packaging semantics are
    ambiguous (e.g. non-consumable storage bins named 'Thùng', piece counts
    whose printed weight is total weight like '8 miếng 120g', or missing
    container descriptors), returns 'unknown' or None rather than guessing.
    """
    name = product_name.strip()
    low = name.lower()

    # Guard against non-carton hardware/storage products like "Thùng đa năng 15 lít".
    if re.search(r"\bthùng\s+(?:đa\s+năng|rác|đựng|nhựa|đá|giữ\s+nhiệt)\b", low):
        return PackagingExtraction(
            product_name=name,
            package_type="unknown",
            package_quantity=None,
            unit_volume_ml=None,
            unit_weight_g=None,
            total_volume_ml=None,
            total_weight_g=None,
            confidence="ambiguous",
            notes="Word 'thùng' refers to a container product, not a multi-unit carton.",
        )

    vol_ml, wt_g, _ = _extract_measure(name)

    # Guard against piece-based cheese/snack packs where printed weight is total weight,
    # e.g. "Phô Mai Con Bò Cười 8 Miếng Light 120g" or "Phô mai Vinamilk 120g 8 miếng".
    if re.search(r"\b\d+\s*miếng\b", low):
        return PackagingExtraction(
            product_name=name,
            package_type="box" if "hộp" in low else "unknown",
            package_quantity=None,
            unit_volume_ml=None,
            unit_weight_g=None,
            total_volume_ml=vol_ml,
            total_weight_g=wt_g,
            confidence="ambiguous",
            notes=(
                "Piece count ('miếng') detected; printed weight typically "
                "reflects total pack weight."
            ),
        )

    package_type = "unknown"
    package_quantity: int | None = None
    notes = ""

    # Pattern 1: Nested carton with explicit pack multiplier:
    # e.g. "Thùng 12 lốc 4 ...", "Thùng 12 lô 4 ...", "Thùng 6 lô 4 ..."
    m_nested = re.search(r"\bthùng\s+(\d+)\s+(?:lốc|lô|vỉ)\s+(\d+)\b", low)
    if m_nested:
        outer = int(m_nested.group(1))
        inner = int(m_nested.group(2))
        package_type = "carton"
        package_quantity = outer * inner
        notes = f"Nested carton ({outer} packs x {inner} units)."
    else:
        # Pattern 2: Carton with trailing multiplier, e.g.:
        # "Thùng 12 sữa Abbott ... hộp 180ml x 4" or "Thùng 12 lốc ... 180ml x 4"
        m_carton_trail = re.search(r"\bthùng\s+(\d+)\b", low)
        m_trail_mult = re.search(r"(?:ml|lít|lit|l|kg|g|gr)\s*[x×]\s*(\d+)\b", low)
        if m_carton_trail and m_trail_mult:
            outer = int(m_carton_trail.group(1))
            inner = int(m_trail_mult.group(1))
            package_type = "carton"
            package_quantity = outer * inner
            notes = f"Carton with trailing multiplier ({outer} x {inner} units)."
        elif m_carton_trail:
            # Pattern 3: Flat carton, e.g. "Thùng 48 sữa NutiMilk ... 180ml"
            # Wait: check if "thùng 12 lốc" appears WITHOUT inner count -> ambiguous!
            if re.search(r"\bthùng\s+\d+\s+(?:lốc|lô)\b", low):
                package_type = "carton"
                package_quantity = None
                notes = (
                    "Carton of packs without explicit units-per-pack count; quantity left unknown."
                )
            else:
                package_type = "carton"
                package_quantity = int(m_carton_trail.group(1))
                notes = f"Flat carton of {package_quantity} units."

    # Pattern 4: Multipack ("Lốc 4 ...", "Lô 4 ...", "Vỉ 4 ...", "Hộp 6 ... hũ 70ml")
    if package_type == "unknown":
        m_pack = re.search(r"\b(?:lốc|lô|vỉ)\s+(\d+)\b", low)
        if m_pack:
            package_type = "pack"
            package_quantity = int(m_pack.group(1))
            notes = f"Multipack of {package_quantity} units."
        else:
            # Gift/multi-jar box, e.g., "Hộp 6 nước yến sào ... hũ 70ml"
            m_box_multi = re.search(r"\bhộp\s+(\d+)\b.*?\b(?:hũ|lọ|chai|gói|túi|lon|ống)\b", low)
            if m_box_multi:
                package_type = "box"
                package_quantity = int(m_box_multi.group(1))
                notes = f"Multi-unit box of {package_quantity} inner units."
            else:
                # Pattern 5: Explicit "N gói x 16g" or "16g x 35 gói"
                m_nx = re.search(
                    r"\b(\d+)\s*(?:gói|hộp|chai|lon|bịch|túi|hũ)\s*[x×]\s*\d+",
                    low,
                )
                if m_nx:
                    package_type = "pack"
                    package_quantity = int(m_nx.group(1))
                    notes = f"Explicit multiplier pack of {package_quantity} units."

    # Pattern 6: Single-unit explicit container keyword ("bịch", "hộp", "chai", "lon", etc.)
    if package_type == "unknown":
        for vn_word, mapped in (
            ("bịch", "pouch"),
            ("túi", "pouch"),
            ("chai", "bottle"),
            ("lon", "can"),
            ("hũ", "jar"),
            ("lọ", "jar"),
            ("hộp", "box"),
            ("gói", "bag"),
            ("ly", "cup"),
        ):
            if re.search(rf"\b{vn_word}\b", low):
                package_type = mapped
                package_quantity = 1
                notes = f"Single {mapped} identified from keyword '{vn_word}'."
                break

    # Compute totals only when both package_quantity and unit measure are known.
    unit_volume_ml = vol_ml if package_quantity is not None else None
    unit_weight_g = wt_g if package_quantity is not None else None
    total_volume_ml: float | None = None
    total_weight_g: float | None = None

    if package_quantity is not None:
        if unit_volume_ml is not None:
            total_volume_ml = round(unit_volume_ml * package_quantity, 2)
        if unit_weight_g is not None:
            total_weight_g = round(unit_weight_g * package_quantity, 2)
    else:
        # Unknown container type: expose single-item measure only if clearly standalone?
        # Keep unit_* None to avoid guessing quantity, and preserve measure as ambiguous note.
        if vol_ml is not None or wt_g is not None:
            notes = (
                notes + " " if notes else ""
            ) + "Package container/quantity not stated in title; unit vs. total ambiguous."

    if (
        package_type != "unknown"
        and package_quantity is not None
        and (total_volume_ml is not None or total_weight_g is not None)
    ):
        confidence = "high"
    elif package_type != "unknown" and package_quantity is not None:
        confidence = "medium"
    else:
        confidence = "ambiguous"

    return PackagingExtraction(
        product_name=name,
        package_type=package_type,
        package_quantity=package_quantity,
        unit_volume_ml=unit_volume_ml,
        unit_weight_g=unit_weight_g,
        total_volume_ml=total_volume_ml,
        total_weight_g=total_weight_g,
        confidence=confidence,
        notes=notes.strip(),
    )


def _sleep_respectfully() -> None:
    time.sleep(REQUEST_DELAY_SECONDS)


def _check_access_or_stop(response: httpx.Response, label: str) -> None:
    """Stop immediately if an unexpected access restriction or rate limit occurs."""
    if response.status_code in (401, 403, 429):
        raise RuntimeError(
            f"Access restriction or rate limit encountered on {label}: HTTP {response.status_code}"
        )
    response.raise_for_status()


def run_live_probe() -> dict[str, Any]:
    """Fetch conservative, permitted public samples and save sanitized fixtures."""
    FIXTURES_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    headers = {
        "User-Agent": USER_AGENT,
        "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
    }

    summary: dict[str, Any] = {
        "collected_at_utc": datetime.now(UTC).isoformat(),
        "base_url": BASE_URL,
        "endpoints_checked": [],
    }

    with httpx.Client(
        follow_redirects=True,
        timeout=REQUEST_TIMEOUT_SECONDS,
        headers=headers,
    ) as client:
        # 1. robots.txt
        r_robots = client.get(f"{BASE_URL}/robots.txt")
        _check_access_or_stop(r_robots, "/robots.txt")
        (FIXTURES_DIR / "robots.txt").write_text(r_robots.text, encoding="utf-8")
        summary["endpoints_checked"].append(
            {"path": "/robots.txt", "status": r_robots.status_code, "bytes": len(r_robots.content)}
        )
        _sleep_respectfully()

        # 2. Public store directory (/api/store-get-list-store)
        r_stores = client.get(f"{BASE_URL}/api/store-get-list-store")
        _check_access_or_stop(r_stores, "/api/store-get-list-store")
        stores_payload = r_stores.json()
        all_stores = stores_payload.get("message", [])
        target_stores = [
            s
            for s in all_stores
            # Nha Trang, An Lac, Da Nang, Thang Long, mini go!
            if s.get("storeID") in (18, 21, 16, 5, 54)
        ]
        sanitized_stores = {
            "source_endpoint": f"{BASE_URL}/api/store-get-list-store",
            "collected_at_utc": summary["collected_at_utc"],
            "total_branches": len(all_stores),
            "sample_branches": target_stores,
        }
        (FIXTURES_DIR / "stores_sample.json").write_text(
            json.dumps(sanitized_stores, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        summary["endpoints_checked"].append(
            {
                "path": "/api/store-get-list-store",
                "status": r_stores.status_code,
                "branches": len(all_stores),
            }
        )
        _sleep_respectfully()

        # 3. Public category sitemap (/sitemap/categories.xml)
        r_cats = client.get(f"{BASE_URL}/sitemap/categories.xml")
        _check_access_or_stop(r_cats, "/sitemap/categories.xml")
        (FIXTURES_DIR / "sitemap_categories.xml").write_text(r_cats.text, encoding="utf-8")
        cat_urls = re.findall(r"<loc>(.*?)</loc>", r_cats.text)
        summary["endpoints_checked"].append(
            {
                "path": "/sitemap/categories.xml",
                "status": r_cats.status_code,
                "categories": len(cat_urls),
            }
        )
        _sleep_respectfully()

        # 4. Static HTML + JSON-LD directory for milk category page 1
        r_bsp = client.get(
            f"{BASE_URL}/bang-san-pham/categories/sua-cac-loai/products-sua-cac-loai-1.html"
        )
        _check_access_or_stop(r_bsp, "/bang-san-pham/categories/sua-cac-loai/...")
        m_ld = re.search(
            r'<script type="application/ld\+json">(.*?)</script>',
            r_bsp.text,
            re.DOTALL,
        )
        if m_ld:
            ld_data = json.loads(m_ld.group(1))
            ld_sample = {
                "source_url": (
                    f"{BASE_URL}/bang-san-pham/categories/sua-cac-loai/products-sua-cac-loai-1.html"
                ),
                "name": ld_data.get("name"),
                "total_items_on_page": ld_data.get("numberOfItems"),
                "sample_items": ld_data.get("itemListElement", [])[:10],
            }
            (FIXTURES_DIR / "category_milk_page1_sample.json").write_text(
                json.dumps(ld_sample, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        summary["endpoints_checked"].append(
            {
                "path": "/bang-san-pham/categories/sua-cac-loai/products-sua-cac-loai-1.html",
                "status": r_bsp.status_code,
            }
        )
        _sleep_respectfully()

        # 5. Public Google Shopping feed (/shopping-feed.xml) — extract dairy/milk sample
        r_feed = client.get(f"{BASE_URL}/shopping-feed.xml")
        _check_access_or_stop(r_feed, "/shopping-feed.xml")
        sf_root = ET.fromstring(r_feed.content)

        all_unique_products: dict[str, dict[str, Any]] = {}
        total_raw_items = 0
        for item in sf_root.findall(".//item"):
            total_raw_items += 1
            pid = item.findtext("g:id", "", GOOGLE_NS)
            if pid in all_unique_products:
                continue
            price_raw = item.findtext("g:price", "0 VND", GOOGLE_NS)
            price_int = int(re.sub(r"[^\d]", "", price_raw) or "0")
            all_unique_products[pid] = {
                "id": pid,
                "title": item.findtext("g:title", "", GOOGLE_NS),
                "brand": item.findtext("g:brand", "", GOOGLE_NS),
                "gtin": item.findtext("g:gtin", "", GOOGLE_NS),
                "price": price_int,
                "currency": "VND",
                "price_raw": price_raw,
                "google_product_category": item.findtext(
                    "g:google_product_category", "", GOOGLE_NS
                ),
                "store_code": item.findtext("g:store_code", "", GOOGLE_NS),
                "availability_feed": item.findtext("g:availability", "", GOOGLE_NS),
                "link": item.findtext("g:link", "", GOOGLE_NS),
                "image_link": item.findtext("g:image_link", "", GOOGLE_NS),
            }

        summary["endpoints_checked"].append(
            {
                "path": "/shopping-feed.xml",
                "status": r_feed.status_code,
                "bytes": len(r_feed.content),
                "raw_items": total_raw_items,
                "unique_items": len(all_unique_products),
            }
        )
        _sleep_respectfully()

        # 6. Public Local Inventory feed (/feeds/local-inventory.xml) — merge availability
        r_inv = client.get(f"{BASE_URL}/feeds/local-inventory.xml")
        _check_access_or_stop(r_inv, "/feeds/local-inventory.xml")
        li_root = ET.fromstring(r_inv.content)
        inv_map: dict[str, dict[str, Any]] = {}
        in_stock_count = 0
        oos_count = 0
        for item in li_root.findall(".//item"):
            pid = item.findtext("g:id", "", GOOGLE_NS)
            avail = item.findtext("g:availability", "", GOOGLE_NS)
            qty = int(item.findtext("g:quantity", "0", GOOGLE_NS) or "0")
            if avail == "in_stock":
                in_stock_count += 1
            else:
                oos_count += 1
            inv_map[pid] = {"availability": avail, "reported_quantity": qty}

        for pid, prod in all_unique_products.items():
            if pid in inv_map:
                prod["availability_local_inventory"] = inv_map[pid]["availability"]

        summary["endpoints_checked"].append(
            {
                "path": "/feeds/local-inventory.xml",
                "status": r_inv.status_code,
                "bytes": len(r_inv.content),
                "in_stock_raw_rows": in_stock_count,
                "out_of_stock_raw_rows": oos_count,
            }
        )

        # Save a compact fixture of milk & dairy items (cartons + key packs/units)
        all_list = list(all_unique_products.values())
        carton_milk = [
            p for p in all_list if "thùng" in p["title"].lower() and "sữa" in p["title"].lower()
        ]
        selected_ids = {p["id"] for p in carton_milk}
        sample_products = list(carton_milk)

        # Add matching 4-packs / single pouches / 1L boxes / dairy edge cases for comparison
        comparison_keywords = [
            "dalatmilk",
            "vinamilk green farm",
            "th true milk",
            "nutimilk",
            "vinamilk 100%",
            "cô gái hà lan",
            "phô mai con bò cười",
            "sữa chua dalatmilk",
            "nước yến sào thiên hoàng",
            "sữa đặc ngôi sao phương nam",
            "thùng đa năng matsu",
        ]
        for p in all_list:
            if p["id"] in selected_ids:
                continue
            low_t = p["title"].lower()
            if any(kw in low_t for kw in comparison_keywords):
                sample_products.append(p)
                selected_ids.add(p["id"])
            if len(sample_products) >= 110:
                break

        milk_fixture = {
            "source_endpoints": [
                f"{BASE_URL}/shopping-feed.xml",
                f"{BASE_URL}/feeds/local-inventory.xml",
            ],
            "collected_at_utc": summary["collected_at_utc"],
            "catalog_stats": {
                "raw_items": total_raw_items,
                "unique_items": len(all_unique_products),
                "duplicate_rows": total_raw_items - len(all_unique_products),
                "store_code": "01907506819954310833",
            },
            "sample_count": len(sample_products),
            "products": sample_products,
        }
        (FIXTURES_DIR / "milk_catalog_sample.json").write_text(
            json.dumps(milk_fixture, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        # Compute full-catalog milk search report while we have all_list in memory
        search_report = build_milk_search_report(all_list, scope="full_public_feed_11992_unique")
        (REPORTS_DIR / "milk_search_comparison.json").write_text(
            json.dumps(search_report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    # Run packaging experiment on saved milk fixture
    packaging_report = run_packaging_experiment(FIXTURES_DIR / "milk_catalog_sample.json")
    (REPORTS_DIR / "packaging_extraction_report.json").write_text(
        json.dumps(packaging_report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (REPORTS_DIR / "probe_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return summary


def build_milk_search_report(products: list[dict[str, Any]], scope: str) -> dict[str, Any]:
    """Evaluate the 8 target Vietnamese queries against real GO! catalog items."""
    query_results: list[dict[str, Any]] = []
    for query in MILK_SEARCH_QUERIES:
        q_low = query.lower()
        tokens_diac = q_low.split()
        tokens_folded = fold_vietnamese(query).split()

        exact_sub = [p for p in products if q_low in p["title"].lower()]
        all_diac = [p for p in products if all(tok in p["title"].lower() for tok in tokens_diac)]
        all_folded = [
            p for p in products if all(tok in fold_vietnamese(p["title"]) for tok in tokens_folded)
        ]
        dairy_only = [p for p in all_diac if p.get("google_product_category") in ("4258", "432")]
        carton_hits = [
            p for p in all_diac if extract_packaging(p["title"]).package_type == "carton"
        ]

        query_results.append(
            {
                "query": query,
                "exact_substring_count": len(exact_sub),
                "all_tokens_diacritic_count": len(all_diac),
                "all_tokens_folded_count": len(all_folded),
                "dairy_category_only_count": len(dairy_only),
                "carton_package_count": len(carton_hits),
                "sample_matches": [
                    {
                        "id": p["id"],
                        "title": p["title"],
                        "price": p["price"],
                        "google_product_category": p.get("google_product_category"),
                    }
                    for p in all_diac[:5]
                ],
            }
        )

    return {
        "scope": scope,
        "total_products_evaluated": len(products),
        "live_go_search_api_status": "blocked_401_unauthorized_without_session_token",
        "queries": query_results,
    }


def run_packaging_experiment(fixture_path: Path) -> dict[str, Any]:
    """Run rule-based packaging extraction on real GO! product samples."""
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    products: list[dict[str, Any]] = fixture.get("products", [])

    extracted_rows: list[dict[str, Any]] = []
    counts_by_type: dict[str, int] = {}
    counts_by_confidence: dict[str, int] = {}

    for prod in products:
        res = extract_packaging(prod["title"])
        counts_by_type[res.package_type] = counts_by_type.get(res.package_type, 0) + 1
        counts_by_confidence[res.confidence] = counts_by_confidence.get(res.confidence, 0) + 1

        price = prod.get("price")
        price_per_liter: float | None = None
        price_per_kg: float | None = None
        if isinstance(price, int) and price > 0:
            if res.total_volume_ml and res.total_volume_ml > 0:
                price_per_liter = round(price / (res.total_volume_ml / 1000.0), 0)
            if res.total_weight_g and res.total_weight_g > 0:
                price_per_kg = round(price / (res.total_weight_g / 1000.0), 0)

        row = {
            "id": prod["id"],
            "price_vnd": price,
            "price_per_liter_vnd": price_per_liter,
            "price_per_kg_vnd": price_per_kg,
            **asdict(res),
        }
        extracted_rows.append(row)

    return {
        "fixture_source": fixture_path.name,
        "total_samples": len(products),
        "counts_by_package_type": counts_by_type,
        "counts_by_confidence": counts_by_confidence,
        "results": extracted_rows,
    }


def run_offline_analysis() -> dict[str, Any]:
    """Re-run packaging extraction and search summary from saved fixtures."""
    fixture_path = FIXTURES_DIR / "milk_catalog_sample.json"
    if not fixture_path.exists():
        raise FileNotFoundError(f"Fixture not found at {fixture_path}. Run with --live first.")
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    packaging_report = run_packaging_experiment(fixture_path)
    (REPORTS_DIR / "packaging_extraction_report.json").write_text(
        json.dumps(packaging_report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return {
        "mode": "offline",
        "total_samples": packaging_report["total_samples"],
        "counts_by_package_type": packaging_report["counts_by_package_type"],
        "counts_by_confidence": packaging_report["counts_by_confidence"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="GO! Vietnam Phase 02 research probe and packaging experiment."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--live",
        action="store_true",
        help="Fetch permitted public samples conservatively from sieuthi-go.vn.",
    )
    group.add_argument(
        "--offline",
        action="store_true",
        help="Run extraction analysis strictly against saved fixtures.",
    )
    args = parser.parse_args(argv)

    try:
        result = run_live_probe() if args.live else run_offline_analysis()
    except (httpx.HTTPError, RuntimeError, FileNotFoundError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
