# Internal Product Taxonomy – MarketPlan V1.0

**Document Version:** 1.1 (Approved — `OQ-01` & `OQ-02` Resolved)  
**Phase:** Phase 03 – Business Requirements & Functional Specification  
**Approved Constraints (`BD-03`, `OQ-01`, `OQ-02`):** Independent Vietnamese grocery taxonomy inspired by the consumer-friendly discovery experience of Bách Hóa Xanh, preserving original GO! source category metadata separately. The initial taxonomy has 2 levels; the database supports arbitrary additional levels via a self-referencing `parent_id` relationship with circular-relationship prevention (no Nested Set or Closure Table). Manual classification always takes precedence over automatic classification with explicit Reset to Auto (`auto_category_id` and `manual_category_id` stored independently).

---

## 1. Design Principles

1. **Decoupled from Packaging & Attributes (`BR-CAT-01`):** Categories represent **product type / culinary purpose**, never packaging format (`Thùng`, `Lốc`, `Hộp`, `Bịch`), unit count (`4`, `48`), volume/weight (`180ml`, `1L`, `500g`), brand (`Vinamilk`, `Dalatmilk`, `TH true MILK`), or dietary modifiers (`Không đường`, `Ít đường`, `Organic`).
   - Example canonical classification:
     - **Level 1 Category:** `Sữa & Chế phẩm sữa` (Dairy & Milk Products)
     - **Level 2 Subcategory:** `Sữa tươi` (Fresh / UHT Milk)
     - **Structured Product Attributes (NOT subcategories):** `package_type = carton`, `package_quantity = 48`, `unit_volume_ml = 180`, `total_volume_ml = 8640`, `sugar_level = low_sugar`, `brand = Dalat Milk`
2. **Two-Level Initial Hierarchy with Self-Referencing Extensibility (`OQ-01`):** The initial V1.0 seed taxonomy uses 2 levels (`Level 1: Ngành hàng chính` -> `Level 2: Nhóm sản phẩm`) for fast mobile navigation and maintainable deterministic rules, while the physical `categories` table uses a self-referencing `parent_id` supporting deeper nesting without Nested Set or Closure Table overhead, and enforcing circular-relationship prevention (`BR-CAT-06`).
3. **Validated Against Phase 02 GO! Source Catalog:** Every one of the **28 GO! top-level categories** (and 25 `google_product_category` IDs across 11,992 unique products) maps cleanly into the proposed taxonomy, specifically resolving Phase 02 classification leaks (such as bird's nest drinks and cereal inside GO!'s `Sữa Các Loại`, or fruit-milk cartons in `Đồ Uống`).
4. **Honest Uncategorized Fallback (`BR-CAT-04`):** Any product that fails deterministic rule matching falls into `Chưa phân loại` (`uncategorized`) rather than being misclassified.

---

## 2. Proposed Level 1 & Level 2 Vietnamese Grocery Taxonomy

| L1 Code | Level 1 (Vietnamese) | Level 1 (English) | Level 2 Subcategories (Vietnamese / English) | Mapped GO! Source Categories (`gcat` / slug) |
| --- | --- | --- | --- | --- |
| `CAT-01` | **Thịt, Cá, Trứng & Hải sản** | Meat, Seafood & Eggs | `Thịt heo` (Pork), `Thịt bò` (Beef), `Thịt gia cầm` (Poultry), `Cá & Thủy hải sản` (Fish & Seafood), `Trứng các loại` (Eggs) | `thit-heo` (87), `thit-bo` (77), `thit-gia-cam` (88), `thuy-hai-san` (89/`4254`), `trung` (90/`4260`), `4253` |
| `CAT-02` | **Rau, Củ, Nấm & Trái cây** | Vegetables, Mushrooms & Fruits | `Rau xanh` (Leafy Greens), `Củ, quả & Nấm` (Roots & Mushrooms), `Trái cây tươi` (Fresh Fruits) | `rau-cu-nam` (79/`4272`), `trai-cay` (80/`4267`) |
| `CAT-03` | **Sữa & Chế phẩm sữa** | Dairy & Milk Products | **`Sữa tươi`** (Fresh/UHT Milk), `Sữa chua ăn & uống` (Yogurt & Probiotics), `Sữa hạt & Sữa đậu nành` (Plant & Soy Milk), `Sữa đặc & Kem đặc` (Condensed Milk), `Sữa lúa mạch & Sữa cacao` (Malt/Cocoa Milk), `Sữa bột & Dinh dưỡng pha sẵn` (Formula & Nutritional Milk), `Phô mai & Bơ` (Cheese & Butter) | `sua-cac-loai` (81/`4258` — filtered via rules), `432` (nutritional milk), select items in `922` (Tet condensed milk) |
| `CAT-04` | **Đồ uống & Giải khát** | Beverages | `Nước suối & Nước khoáng` (Water), `Nước ngọt & Trà đóng chai` (Soft Drinks & RTD Tea), `Nước ép & Sữa trái cây` (Juices & Fruit-Milk Drinks), `Nước yến & Thức uống dinh dưỡng` (Bird's Nest & Health Drinks), `Cà phê & Trà pha chế` (Coffee & Tea), `Bia & Đồ uống có cồn` (Beer & Alcohol) | `do-uong-cac-loai` (66/`423`, `499654`), bird's nest drinks re-routed from `4258` |
| `CAT-05` | **Gạo, Mì, Bún & Ngũ cốc** | Rice, Noodles & Cereals | `Gạo & Nếp` (Rice), `Mì ăn liền` (Instant Noodles), `Bún, Phở, Miến & Hủ tiếu` (Dry Noodles), `Bột ngũ cốc & Yến mạch` (Cereal & Oats), `Bột làm bánh & Bột chế biến` (Flours) | `gao-mi-bun` (84/`4286`), cereal powders re-routed from `4258` |
| `CAT-06` | **Dầu ăn, Nước chấm & Gia vị** | Oils, Sauces & Seasonings | `Dầu ăn` (Cooking Oils), `Nước mắm, Nước tương & Tương ớt` (Sauces), `Hạt nêm, Đường, Muối & Bột ngọt` (Seasonings), `Gia vị nêm sẵn & Xốt` (Marinades & Dressings) | `nguyen-lieu-gia-vi` (83/`4296`) |
| `CAT-07` | **Thực phẩm đông mát & Chế biến sẵn** | Chilled, Frozen & Ready-to-Eat | `Xúc xích, Chả & Đồ nguội` (Sausages & Deli), `Thực phẩm đông lạnh` (Frozen Foods), `Đồ hộp & Thực phẩm khô` (Canned & Dry Foods), `Món ăn nhanh & Chế biến sẵn` (Ready Meals), `Kim chi & Đồ muối chua` (Pickled Foods) | `thuc-pham-dong-mat` (86/`4248`), `xuc-xich-do-hop` (64), `mon-an-nhanh` (85) |
| `CAT-08` | **Bánh mì & Bánh kẹo** | Bakery & Confectionery | `Bánh mì & Bánh tươi` (Bakery), `Bánh quy, Bánh xốp & Bánh bông lan` (Biscuits & Cakes), `Snack & Hạt dinh dưỡng` (Snacks & Nuts), `Kẹo & Sôcôla` (Candy & Chocolate) | `banh-mi` (82/`4264`), `banh-keo-cac-loai` (65/`4302`), seasonal sweets in `922` |
| `CAT-09` | **Chăm sóc cá nhân** | Personal Care | `Dầu gội & Dầu xả` (Hair Care), `Sữa tắm & Xà phòng` (Body Wash & Soap), `Chăm sóc da mặt` (Facial Care), `Chăm sóc răng miệng` (Oral Care), `Vệ sinh cá nhân & Băng vệ sinh` (Hygiene) | `cham-soc-ca-nhan` (68/`495`) |
| `CAT-10` | **Chăm sóc nhà cửa & Giấy** | Home Care & Paper Goods | `Giặt giũ & Xả vải` (Laundry), `Rửa chén & Tẩy rửa` (Cleaning), `Khăn giấy & Giấy vệ sinh` (Tissues & Toilet Paper), `Khử mùi & Diệt côn trùng` (Air Care & Pest Control) | `cham-soc-nha-cua` (67/`2333`), `khan-giay-ve-sinh` (70/`2364`) |
| `CAT-11` | **Mẹ & Bé** | Baby & Mom Care | `Tã & Bỉm cho bé` (Diapers), `Chăm sóc & Vệ sinh cho bé` (Baby Care), `Bình sữa & Phụ kiện` (Feeding Accessories) | `cham-soc-cho-be` (69/`536`) |
| `CAT-12` | **Đồ dùng gia đình & Nhà bếp** | Home, Kitchen & Appliances | `Đồ dùng nhà bếp` (Cookware & Utensils), `Đồ dùng gia đình & Lưu trữ` (Home & Storage), `Đồ điện gia dụng` (Small Appliances) | `do-dung-gia-dinh` (71/`626`), `do-dung-nha-bep` (72/`666`), `do-dien-gia-dung` (73/`2268`) |
| `CAT-13` | **Thời trang, Thú cưng & Khác** | Fashion, Pets, Seasonal & Misc | `Thời trang` (Apparel), `Chăm sóc thú cưng` (Pet Food & Care), `Hoa tươi & Hạt giống` (Flowers & Seeds), `Quà tặng & Hàng theo mùa` (Seasonal Gift Sets) | `thoi-trang` (76/`166`), `cham-soc-thu-cung` (75/`2`), `hoa-tuoi-hat-giong` (74/`3426`), `gio-qua-tet` (58), `uu-dai-giang-sinh` (50) |
| `CAT-00` | **Chưa phân loại** | Uncategorized | *(System fallback bucket)* | Any product with ambiguous/unmatched source category or failing rule confidence |

---

## 3. Solving Phase 02 Classification Issues: Dairy Deep Dive

Phase 02 revealed that naive title matching for `"sữa tươi"` misses major fresh milk cartons because GO! titles frequently omit `"tươi"` (e.g., `Thùng 12 lô 4 sữa Vinamilk Green Farm 100% không đường 180ml`, `Thùng 12 lốc 4 Sữa Dalatmilk không đường 180ml`, `Thùng 48 sữa NutiMilk không đường 180ml`, `Thùng 48 sữa bịch TH true Milk ít đường 220ml`).

### 3.1 Proposed Deterministic Classification Pipeline for `CAT-03 -> Sữa tươi`

Rules execute in strict priority order (after checking for manual override per `BR-CAT-03`):

1. **Negative Category / Non-Food Exclusions (Highest Priority):**
   - If source `google_product_category` is `495` (Personal Care), `4302` (Confectionery), `536` (Baby non-food), `626` (Houseware), `2` (Pets) OR title matches `sữa tắm`, `sữa rửa mặt`, `sữa dưỡng thể`, `bánh`, `kẹo`, `socola sữa`, `bình sữa`, `thùng đa năng` -> **Never classify as `CAT-03`**.
2. **Re-Routing Misplaced Items Out of GO! `4258` (`Sữa Các Loại`):**
   - `nước yến` / `yến sào` -> `CAT-04 -> Nước yến & Thức uống dinh dưỡng`.
   - `bột ngũ cốc` / `yến mạch` -> `CAT-05 -> Bột ngũ cốc & Yến mạch`.
   - `phô mai` / `bơ lạt` / `bơ mặn` -> `CAT-03 -> Phô mai & Bơ`.
   - `sữa chua` / `probi` / `yakult` / `yogurt` -> `CAT-03 -> Sữa chua ăn & uống`.
   - `sữa đậu nành` / `sữa hạt` / `óc chó` / `hạnh nhân` / `sữa bắp` -> `CAT-03 -> Sữa hạt & Sữa đậu nành`.
   - `sữa đặc` / `kem đặc` -> `CAT-03 -> Sữa đặc & Kem đặc`.
   - `lúa mạch` / `milo` / `ovaltine` / `malto` / `thạch cacao` -> `CAT-03 -> Sữa lúa mạch & Sữa cacao`.
   - `sữa trái cây` / `juice milk` / `nutriboost` / `juicy milk` -> `CAT-04 -> Nước ép & Sữa trái cây`.
   - `spdd` / `ensure` / `abbott grow` / `growplus` / `pediasure` / `sure prevent` / `hộp thiếc` -> `CAT-03 -> Sữa bột & Dinh dưỡng pha sẵn`.
3. **Positive Match for `CAT-03 -> Sữa tươi` (Fresh / UHT Liquid Milk):**
   - Within GO! `4258` (and not matched by exclusion/sub-bucket rules above):
     - Title contains `sữa tươi` OR `sữa tiệt trùng` OR `sữa thanh trùng` OR `sữa nguyên kem`, **OR**
     - Title contains `sữa` (or `sữa bịch`) AND matches a verified fresh-milk brand/product line dictionary (`Vinamilk 100%`, `Vinamilk Green Farm`, `Dalatmilk`, `TH true Milk`, `NutiMilk`, `Cô Gái Hà Lan`, `Mộc Châu`, `Lothamilk`, `Devondale`, `Meadow Fresh`, `Prosperite`) with liquid volume (`ml` / `l` / `lít`) -> Classify as **`CAT-03 -> Sữa tươi`**!
   - **Verified Impact on Phase 02 Fixture:** All Dalatmilk 180ml cartons (`không đường`, `có đường`, `ít đường`), Vinamilk Green Farm 180ml cartons, NutiMilk 110ml/180ml cartons, and TH true Milk 220ml pouch cartons classify cleanly into **`Sữa tươi`** even when `"tươi"` is missing from the GO! title!
4. **Fallback:** Items in `4258` not matching any specific subcategory remain at `CAT-03` parent level or `CAT-00` (`Chưa phân loại`) until reviewed by the user.

---

## 4. Category-Specific Product Attributes (`FR-05-14`)

Attributes are stored separately from the category tree and extracted deterministically from titles (returning `unknown` when absent):

| Applicable Category | Attribute Key | Vietnamese Label | Canonical Values | Example Title Patterns |
| --- | --- | --- | --- | --- |
| **All Products** | `package_type` | Loại đóng gói | `carton` (Thùng), `pack` (Lốc/Lô/Vỉ), `box` (Hộp), `pouch` (Bịch/Túi), `bottle` (Chai), `can` (Lon), `jar` (Hũ/Lọ), `bag` (Gói), `cup` (Ly), `unknown` | `Thùng 12 lốc 4`, `Thùng 48`, `Lô 4`, `Sữa bịch` |
| **All Products** | `package_quantity` | Số lượng đơn vị | Integer (`1`, `4`, `6`, `24`, `48`, ...) or `null` | `12 × 4 = 48`, `Thùng 48`, `Lốc 4` |
| **All Products** | `unit_volume_ml` / `total_volume_ml` | Dung tích | Float (ml) or `null` | `180ml`, `220ml`, `1L`, `1 lít` |
| **All Products** | `unit_weight_g` / `total_weight_g` | Khối lượng | Float (g) or `null` | `100g`, `500g`, `1.284kg` |
| **`CAT-03` (Dairy)** | `sugar_level` | Độ ngọt / Đường | `no_sugar` (Không đường), `low_sugar` (Ít đường / Rất ít đường), `sweetened` (Có đường), `unsweetened_pure` (Nguyên chất), `unknown` | `không đường`, `khôngđường`, `ít đường`, `rất ít đường`, `có đường`, `nguyên chất` |
| **`CAT-03` (Dairy)** | `flavor` | Hương vị | `plain` (Tự nhiên/Không vị), `chocolate` (Socola), `strawberry` (Dâu), `vanilla` (Vani), `fruit_other` (Trái cây/Khác), `unknown` | `vị dâu`, `socola`, `hương vani`, `vị chuối` |
| **`CAT-03` (Dairy)** | `milk_processing` | Loại xử lý | `uht` (Tiệt trùng), `pasteurized` (Thanh trùng), `organic` (Organic), `unknown` | `tiệt trùng`, `thanh trùng`, `organic` |
