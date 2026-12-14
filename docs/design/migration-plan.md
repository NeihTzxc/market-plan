# Alembic Migration Plan – MarketPlan V1.0

**Baseline Version:** 1.2 (Approved & Implemented in Phase 05)  
**Existing Alembic Setup:** [backend/alembic.ini](../../backend/alembic.ini), [backend/migrations/env.py](../../backend/migrations/env.py) (`render_as_batch=True` enabled; `include_object` excludes `products_fts` and `products_fts_*` shadow tables from autogenerate)  
**Status:** **Implemented in Phase 05**

---

## 1. Approved Migration Sequence & Separate Seed Mechanism

### Revision 1: `0001_initial_domain_schema`
Creates all **12 relational tables**, constraints, and **23 explicit indexes** in strict foreign-key dependency order:

1. **Independent root tables:** `providers`, `categories`.
2. **Provider-dependent tables:** `branches` (FK `providers`), `source_category_mappings` (FK `providers`, `categories`), `sync_runs` (FK `providers`), `app_settings` (FK `branches`).
3. **Catalog core:** `products` (FK `providers`, `categories`).
4. **Product & sync dependents:** `product_price_history` (FK `products`, `sync_runs`), `manual_branch_prices` (FK `products`, `branches`), `sync_conflicts` (FK `sync_runs`, `providers`, `products`).
5. **Shopping planner:** `shopping_lists` (FK `branches`), `shopping_list_items` (FK `shopping_lists`, `products`).
6. **Indexes:** All 23 explicit unique, composite, and partial indexes defined in [index-strategy.md](./index-strategy.md).

### Revision 2: `0002_products_fts_virtual_table`
Creates the content-storing SQLite FTS5 virtual table via explicit `op.execute(...)` (not Alembic autogenerate):
```sql
CREATE VIRTUAL TABLE products_fts USING fts5(
    name_raw, name_folded, brand_folded, category_folded, synonyms_folded,
    tokenize = 'unicode61 remove_diacritics 0'
);
```
Downgrade drops `products_fts` cleanly (`DROP TABLE IF EXISTS products_fts`). `migrations/env.py` configures `include_object` so future Alembic autogenerate runs ignore `products_fts` and all `products_fts_*` shadow tables.

### Explicit Idempotent Seed Mechanism (`make seed` / `python -m app.database.seed`)
Separated from schema migrations for idempotency and manual-edit safety:
1. **Initial Provider:** `providers` row `code='go_market'`, `name='GO! Vietnam'`, `base_url='https://sieuthi-go.vn'`, `is_active=1`.
2. **Initial Internal Taxonomy (`product-taxonomy.md`):**
   - Protected system fallback: `CAT-00` (`chua-phan-loai`, `Chưa phân loại`, `is_system_fallback=1`).
   - 13 Level 1 root categories (`CAT-01`–`CAT-13`).
   - All approved Level 2 subcategories (`CAT-01-01`..`CAT-13-04`) referencing their parent `id`.
3. **GO! Source Category Mappings:** Default mappings for all 25 verified GO! `google_product_category` IDs (`4258 -> CAT-03`, `432 -> CAT-03-06`, `423 -> CAT-04`, `495 -> CAT-09`, etc.).
4. **Singleton App Settings Row:** `app_settings` row `id=1`, `default_branch_id=NULL`, `show_remote_images=0` (`BLK-01`/`OQ-13`), `default_catalog_sort='relevance'`.
5. **Non-Overwriting Guarantee:** Existing manually modified settings, categories, or mappings are never overwritten on repeated seed runs.

---

## 2. SQLite Batch Migration & Upgrade/Downgrade Strategy

- **SQLite `ALTER TABLE` Limitations:** SQLite cannot natively alter column constraints, drop foreign keys, or modify `CHECK` constraints in place. Alembic's `render_as_batch=True` (already configured in `env.py`) safely handles future schema changes via copy-and-move table recreation.
- **Foreign Keys During Batch Migrations:** Because SQLite batch table recreation drops and renames tables, future batch migrations touching referenced tables must disable `PRAGMA foreign_keys=OFF` only inside the migration transaction, run `PRAGMA foreign_key_check` immediately after, and re-enable `PRAGMA foreign_keys=ON`.
- **Upgrade Strategy & Pre-Migration Backup:**
  1. Take a consistent SQLite online backup (`sqlite3 ./data/marketplan.db ".backup ..."`).
  2. Run `make migrate` (`cd backend && uv run alembic upgrade head`).
  3. Verify `PRAGMA integrity_check` and `PRAGMA foreign_key_check`.
- **Downgrade Limitations:**
  - `0002` downgrade removes seeded rows only if unreferenced (blocked safely by `ON DELETE RESTRICT` if products exist).
  - `0001` downgrade drops tables in reverse FK order (`products_fts` -> `shopping_list_items` -> `shopping_lists` -> `sync_conflicts` -> `manual_branch_prices` -> `product_price_history` -> `products` -> `app_settings` -> `sync_runs` -> `source_category_mappings` -> `branches` -> `categories` -> `providers`). Destructive downgrades in production should always restore from the pre-migration SQLite backup instead.
- **Existing Database Compatibility:** Currently `./data/marketplan.db` has zero domain tables (`migrations/versions/` contains only `.gitkeep`). `0001` applies cleanly on both fresh and existing Phase 01 databases.
