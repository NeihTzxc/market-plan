# Unit Price & Fixed-Point Monetary Calculation Design – MarketPlan V1.0

**Phase:** Phase 04 – Physical Database Design & REST API Contract  
**Related Requirements:** `OQ-07`, `FR-03-09`, `FR-05-12`, `FR-06-07`–`09`, `FR-07-08`, `BR-PRICE-01`, `BR-PRICE-08`, `BR-PRICE-09`, `BR-SEARCH-02`, `BR-SHOP-04`, `BR-SHOP-12`, `AC-I`  
**Related ADR:** `ADR-006`

---

## 1. Normalized Unit Price Calculation Rules

Unit prices are computed dynamically from the **active resolved price** (`effective_price_vnd` per `BR-PRICE-10`) so manual branch overrides immediately update unit prices.

### Preconditions (Strict Guardrails)
1. `effective_price_vnd` is NOT `NULL` and `> 0`.
2. `normalization_confidence == 'high'` (never compute unit prices from `ambiguous` or `unknown` packaging per `BR-PRICE-09`).
3. Denominator is strictly `> 0` (zero denominator is impossible and guarded explicitly).
4. **Never** infer carton selling prices by multiplying unit/4-pack prices (`BR-PRICE-08`).

### Canonical Units & Exact Arithmetic Formulas

Using Python `decimal.Decimal` (never binary `float` for monetary display rounding):

| Metric | Canonical Unit | Required Fields | Exact Formula | Verified Example (`g:id=892001`: `407,000 VND`, `48 × 180ml = 8,640ml`) |
| --- | --- | --- | --- | --- |
| **Price per Unit** | `VND / unit` | `package_quantity > 1` | `Decimal(price) / Decimal(package_quantity)` | `407000 / 48 = 8479.166...` -> **`8,479 VND/đơn vị`** |
| **Price per Liter** | `VND / L` | `total_volume_ml > 0` | `(Decimal(price) * Decimal(1000)) / Decimal(total_volume_ml)` | `(407000 * 1000) / 8640 = 47106.481...` -> **`47,106 VND/lít`** |
| **Price per Kilogram** | `VND / kg` | `total_weight_g > 0` | `(Decimal(price) * Decimal(1000)) / Decimal(total_weight_g)` | `145000 VND / 500g` -> `(145000 * 1000) / 500` = **`290,000 VND/kg`** |

### Display Rounding vs. Sorting Precision
- **Display Rounding (Proposed in `ADR-006`):** `ROUND_HALF_UP` to nearest integer VND (`Decimal.quantize(Decimal("1"), rounding=ROUND_HALF_UP)`). Vietnamese Dong has no fractional sub-units in retail.
- **Sorting Precision:** SQL `ORDER BY` sorts on the unrounded exact ratio `(effective_price_vnd * 1000.0) / total_volume_ml` (or `total_weight_g` / `package_quantity`) with tie-breaker `products.id ASC`, placing non-comparable or `NULL` unit prices **strictly last** (`(sort_key IS NULL) ASC`).
- **Comparable Dimensions Rule (`BR-SEARCH-02`):** `unit_price_liter_asc` operates only on `measurement_dimension == 'volume'` (`total_volume_ml > 0`); `unit_price_kg_asc` operates only on `measurement_dimension == 'weight'` (`total_weight_g > 0`). VND/L and VND/kg are never intermingled.

---

## 2. Fixed-Point Shopping Quantity & VND Line-Total Rounding (`OQ-07`)

### Storage & Scale
- `shopping_list_items.quantity_scaled`: `INTEGER`, scale **1000** (`1 = 1000`, `2 = 2000`, `0.5 kg = 500`, `1.25 kg = 1250`, `0.125 kg = 125`).
- Valid range: `1 <= quantity_scaled <= 100_000_000` (`0.001` to `100,000.000`).
- Packaged products (`quantity_mode == 'packaged'`): must satisfy `quantity_scaled % 1000 == 0`.
- Unsupported precision (e.g., `"0.1234"`, `"1.5"` for packaged) is rejected with HTTP `422 INVALID_QUANTITY` — never silently truncated.

### Deterministic Integer VND Rounding Policy (Proposed in `ADR-006`)
Because `quantity_scaled` is an integer scaled by `1000` and `estimated_unit_price_vnd` is an integer VND, the exact line subtotal is:

$$\text{line\_total\_vnd} = \left\lfloor \frac{\text{quantity\_scaled} \times \text{estimated\_unit\_price\_vnd} + 500}{1000} \right\rfloor$$

This implements exact **integer half-up (`ROUND_HALF_UP`)** with **zero floating-point arithmetic**:
- `1.000 × 407,000` -> `(1000 * 407000 + 500) // 1000 = 407,000 VND` (exact).
- `0.500 kg × 145,000` -> `(500 * 145000 + 500) // 1000 = 72,500 VND` (exact).
- `0.333 kg × 100,000` -> `(333 * 100000 + 500) // 1000 = 33,300 VND` (exact).
- `0.125 kg × 10,005` -> `(125 * 10005 + 500) // 1000 = 1,251 VND` (exact `1250.625` rounded half-up to `1,251 VND`).

**Shopping List Estimated Total:**
- `known_estimated_subtotal_vnd = SUM(line_total_vnd)` over all items where `estimated_unit_price_vnd IS NOT NULL`.
- `unknown_price_item_count = COUNT(*)` where `estimated_unit_price_vnd IS NULL`.
- `is_estimated_total_complete = (unknown_price_item_count == 0)`.
- Unknown-price items never contribute `0` to a "complete" total (`BR-SHOP-11`).
