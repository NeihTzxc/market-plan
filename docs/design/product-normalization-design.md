# Product Normalization & Classification Design – MarketPlan V1.0

**Phase:** Phase 04 – Physical Database Design & REST API Contract  
**Related Requirements:** `BD-03`, `OQ-02`, `OQ-03`, `FR-03-07`, `FR-03-08`, `FR-04-02`–`FR-04-05`, `FR-05-14`, `FR-08-06`, `FR-08-07`, `BR-CAT-01`–`BR-CAT-05`, `BR-SYNC-13`, `AC-A`, `AC-H`, `AC-J`  
**Status:** Proposed Deterministic Pipeline (Zero AI/LLM)

---

## 1. Justified Pipeline Stage Ordering

The normalization pipeline executes in a strict, deterministic, **idempotent** sequence:

1. **Parse & Validate Source Identity:** Discard records with empty `source_product_id` or empty `source_name`; validate `https://` URLs and integer VND prices.
2. **Group & Resolve Duplicate Source Records (`OQ-03` — BEFORE Attribute Extraction & Classification):**
   - *Why here?* Deduplicating and merging raw source records first guarantees that downstream packaging extraction, classification, and pricing run exactly once per unique `(provider_id, source_product_id)` and are **100% independent of XML row ordering**.
   - **Order-Independent Reduction Algorithm:**
     - Group all raw `ProviderProduct` rows by `source_product_id`.
     - For each field (`source_name`, `brand_raw`, `barcode`, `source_category_raw`, `reference_price_vnd`, `source_url`, `source_image_url`, `description`):
       - Collect the set of distinct non-null normalized values `V`.
       - If `|V| == 0`: value is `None` (`Unknown`).
       - If `|V| == 1`: unanimous / compatible merge -> use that single value (`merged_non_conflicting` if some rows were null).
       - If `|V| > 1` (**Conflict**):
         - Sort `V` canonically for deterministic `conflicting_values_json` logging in `sync_conflicts`.
         - **If product already exists in DB** and has a previously valid value for that field: **preserve the existing valid DB value** (`resolution_action = 'preserved_existing'`).
         - **If product is new** (or had no previous valid value): set `reference_price_vnd = None` (`Unknown`, `resolution_action = 'set_unknown'`); for required `source_name`, preserve existing or mark conflict and use lexicographically smallest canonical string while flagging conflict (or skip ambiguous title mutation).
         - **Never** emit a `product_price_history` event for an unresolved price conflict.
     - Same set-based reduction applies to `ProviderAvailability` (`in_stock` vs `out_of_stock` conflict -> preserve existing or `unknown`).
3. **Normalize Display Text:** Collapse whitespace, fix known verified spacing typos (`khôngđường -> không đường`, `hộp100g -> hộp 100g`) without mutating `source_name`.
4. **Normalize Brand:** Strip trailing country-of-origin parentheses (`"Dalat Milk (Việt Nam)" -> "Dalat Milk"`, `"Grow Gold (Mỹ)" -> "Grow Gold"`). Map generic GO! placeholders (`"Siêu Thị GO!"`, `"Việt Nam"`, `"Trung Quốc"`) to `brand_normalized = None` (`Unknown`) so they do not pollute brand facets.
5. **Extract Packaging Type & Quantity:** Deterministic ordered regex rules (validated on 110 Phase 02 samples with 90/110 high-confidence and 0 false positives):
   - Negative non-consumable guard first (e.g., `"Thùng đa năng Matsu lock 15 lít"` -> `package_type='unknown'`, `normalization_confidence='ambiguous'`).
   - Nested cartons: `Thùng (\d+)\s*(?:lốc|lô)\s*(\d+)` -> `package_type='carton'`, `package_quantity = m1 * m2` (e.g., `12 * 4 = 48`).
   - Trailing-multiplier cartons: `Thùng (\d+).*?x\s*(\d+)` -> `package_type='carton'`, `package_quantity = m1 * m2` (e.g., `Thùng 12 sữa Abbott Grow Gold ... 180ml x 4` -> `48`).
   - Direct cartons: `Thùng (\d+)` -> `package_type='carton'`, `package_quantity = m1` (e.g., `Thùng 48 sữa NutiMilk`).
   - Multipacks: `(?:Lốc|Lô|Vỉ)\s*(\d+)` -> `package_type='pack'`, `package_quantity = m1`.
   - Single containers: `Hộp` (`box`), `Bịch`/`Túi` (`pouch`), `Chai` (`bottle`), `Lon` (`can`), `Hũ`/`Lọ` (`jar`), `Gói` (`bag`), `Ly` (`cup`) with optional count `Hộp (\d+)`.
   - Piece-count ambiguity guard: `(\d+)\s*miếng` (e.g., `Phô mai Con Bò Cười 8 Miếng 120g`) -> do **not** multiply total weight by piece count; mark `normalization_confidence='ambiguous'`.
6. **Extract Unit Volume & Unit Weight:** Parse `(\d+(?:[.,]\d+)?)\s*(ml|l|lít|lit|g|gr|kg)` (rejecting weight ranges like `400-500g` or `1-1.2kg` as `ambiguous` rather than guessing). Normalize `L/lít -> * 1000 ml`, `kg -> * 1000 g`.
7. **Calculate Derived Measurements:**
   - When `normalization_confidence == 'high'` and `package_quantity` and `unit_volume_ml` exist -> `total_volume_ml = package_quantity * unit_volume_ml`, `measurement_dimension = 'volume'`.
   - When `normalization_confidence == 'high'` and `package_quantity` and `unit_weight_g` exist -> `total_weight_g = package_quantity * unit_weight_g`, `measurement_dimension = 'weight'`.
   - Single-container items with total weight/volume (`hộp 965ml`, `lon 380g`) -> `package_quantity = 1`, `total_* = unit_*`.
8. **Extract Category-Specific Attributes (Dairy):**
   - `sugar_level`: `không đường`/`khôngđường` -> `no_sugar`; `rất ít đường`/`ít đường` -> `low_sugar`; `có đường` -> `sweetened`; `nguyên chất` -> `unsweetened_pure`; else `unknown`.
   - `flavor`: `socola`/`chocolate` -> `chocolate`; `dâu` -> `strawberry`; `vani` -> `vanilla`; else `unknown`.
   - `milk_processing`: `tiệt trùng` -> `uht`; `thanh trùng` -> `pasteurized`; `organic` -> `organic`; else `unknown`.
9. **Map Source Categories & Classify Internal Category (`auto_category_id`):**
   - Step 9a: Negative non-food exclusions (`gcat` in `{495, 4302, 536, 626, 2}` or title matches `sữa tắm`, `sữa rửa mặt`, `socola sữa`, `bình sữa`, `thùng đa năng`) -> route strictly via non-food mapping, never `CAT-03`.
   - Step 9b: Subtype re-routing (e.g., `nước yến` -> `CAT-04`, `bột ngũ cốc` -> `CAT-05`, `sữa trái cây` -> `CAT-04`, `sữa chua` / `sữa đậu nành` / `sữa đặc` / `phô mai` / `abbott grow` -> respective `CAT-03` L2 subcategories).
   - Step 9c: Positive `CAT-03-01 Sữa tươi` rule (explicit `sữa tươi`/`tiệt trùng`/`thanh trùng`/`nguyên kem`, OR `gcat=4258` + `sữa` + verified fresh-milk line `Dalatmilk`/`Vinamilk 100%`/`Vinamilk Green Farm`/`NutiMilk`/`TH true Milk`/`Cô Gái Hà Lan`/`Mộc Châu` + liquid volume).
   - Step 9d: Fallback to `source_category_mappings` default for `(provider_id, source_category_raw)`, else `CAT-00 Chưa phân loại`.
10. **Preserve Manual Overrides (`OQ-02`):** Compute `effective_category_id = existing.manual_category_id or auto_category_id`. Sync **never** modifies `manual_category_id`.

---

## 2. Verified Phase 02 Normalization Examples

| Source Title (`g:id`) | Source Cat | Normalized Result |
| --- | --- | --- |
| `Thùng 12 lốc 4 sữa tươi tiệt trùng Dalatmilk ít đường 180ml` (`892001`) | `4258` | `CAT-03-01 Sữa tươi`, `carton`, qty `48`, `180ml`, total `8640ml`, `low_sugar`, `uht`, `high` |
| `Thùng 12 lốc 4 Sữa Dalatmilk không đường 180ml` (`1107858`, omits `"tươi"`) | `4258` | `CAT-03-01 Sữa tươi`, `carton`, qty `48`, `180ml`, total `8640ml`, `no_sugar`, `high` |
| `Thùng 12 sữa Abbott Grow Gold hương vani hộp 180ml x 4` (`259125`) | `432` | `CAT-03-06 Sữa bột & Dinh dưỡng pha sẵn`, `carton`, qty `48`, `180ml`, total `8640ml`, `vanilla`, `high` |
| `Lô 4 sữa tươi organic Vinamilk 100% khôngđường 180ml` (`64762`) | `4258` | `CAT-03-01 Sữa tươi`, `pack`, qty `4`, `180ml`, total `720ml`, `no_sugar`, `organic`, `high` |
| `Sữa bịch TH true Milk nguyên chất 220ml` | `4258` | `CAT-03-01 Sữa tươi`, `pouch`, qty `1`, `220ml`, total `220ml`, `unsweetened_pure`, `high` |
| `Sữa đặc Ngôi Sao Phương Nam hộp 1.284kg` | `4258` | `CAT-03-04 Sữa đặc & Kem đặc`, `box`, qty `1`, `1284g`, total `1284g`, `high` |
| `Phô mai Con Bò Cười 8 Miếng Light 120g` | `4258` | `CAT-03-07 Phô mai & Bơ`, `unknown` qty, `total_weight_g=120g`, `normalization_confidence='ambiguous'` |
| `Thùng đa năng Matsu lock 15 lít` | `626` | `CAT-12 Đồ dùng gia đình & Lưu trữ`, `package_type='unknown'`, `ambiguous` (not a milk carton!) |
| `Sữa tắm Lifebuoy 800g` (non-food `"sữa"`) | `495` | `CAT-09-02 Sữa tắm & Xà phòng` (blocked by Stage 9a exclusion from `CAT-03`) |
| Duplicate `g:id=892001` with conflicting prices `407000` & `412000` | `4258` | Existing product preserves `407000`; new product gets `reference_price_vnd=NULL`; logged in `sync_conflicts`; zero price history row created (`OQ-03`) |
