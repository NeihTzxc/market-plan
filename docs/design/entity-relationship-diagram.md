# Entity Relationship Diagrams – MarketPlan V1.0

**Phase:** Phase 04 – Physical Database Design & REST API Contract  
**Companion Documents:** [database-design.md](./database-design.md), [data-dictionary.md](./data-dictionary.md)

All diagrams below reflect the exact **12 relational tables** and **1 FTS5 virtual table** of MarketPlan V1.0. No speculative or deferred V1.1 tables are included.

---

## 1. Complete V1.0 Entity Relationship Diagram

```mermaid
erDiagram
    providers ||--o{ branches : "operates"
    providers ||--o{ source_category_mappings : "defines"
    providers ||--o{ products : "supplies"
    providers ||--o{ sync_runs : "synced_by"
    providers ||--o{ sync_conflicts : "reports"

    categories ||--o{ categories : "parent_of"
    categories ||--o{ source_category_mappings : "mapped_to"
    categories ||--o{ products : "auto_classifies"
    categories ||--o{ products : "manual_classifies"
    categories ||--o{ products : "effective_classifies"

    products ||--|| products_fts : "indexed_in (1:1 rowid)"
    products ||--o{ product_price_history : "records"
    products ||--o{ manual_branch_prices : "overridden_by"
    products ||--o{ shopping_list_items : "referenced_by"
    products ||--o{ sync_conflicts : "affected_by"

    branches ||--o{ manual_branch_prices : "scoped_to"
    branches ||--o{ shopping_lists : "intended_for"
    branches ||--o{ app_settings : "default_for"

    shopping_lists ||--o{ shopping_list_items : "contains"

    sync_runs ||--o{ product_price_history : "observes"
    sync_runs ||--o{ sync_conflicts : "logs"
```

---

## 2. Focused Diagram 1: Provider and Product Catalog

```mermaid
erDiagram
    providers {
        INTEGER id PK
        TEXT code UK
        TEXT name
        TEXT base_url
        INTEGER is_active
    }

    branches {
        INTEGER id PK
        INTEGER provider_id FK,UK
        TEXT source_branch_id UK
        TEXT source_site_code
        TEXT name
        TEXT address
        INTEGER is_active
        TEXT last_seen_at
    }

    products {
        INTEGER id PK
        INTEGER provider_id FK,UK
        TEXT source_product_id UK
        TEXT source_name
        TEXT normalized_name
        TEXT brand_normalized
        TEXT barcode
        INTEGER effective_category_id FK
        TEXT package_type
        INTEGER package_quantity
        REAL total_volume_ml
        REAL total_weight_g
        TEXT sugar_level
        INTEGER reference_price_vnd
        TEXT reference_availability
        TEXT last_seen_at
        TEXT lifecycle_status
    }

    products_fts {
        INTEGER rowid PK
        TEXT name_raw
        TEXT name_folded
        TEXT brand_folded
        TEXT category_folded
        TEXT synonyms_folded
    }

    app_settings {
        INTEGER id PK
        INTEGER default_branch_id FK
        INTEGER show_remote_images
        TEXT default_catalog_sort
    }

    providers ||--o{ branches : "has"
    providers ||--o{ products : "supplies"
    products ||--|| products_fts : "1:1 rowid"
    branches |o--o{ app_settings : "preferred_default"
```

---

## 3. Focused Diagram 2: Product Categories and Classification

```mermaid
erDiagram
    categories {
        INTEGER id PK
        INTEGER parent_id FK
        TEXT code UK
        TEXT slug UK
        TEXT name
        INTEGER sort_order
        INTEGER is_active
        INTEGER is_system_fallback
    }

    source_category_mappings {
        INTEGER id PK
        INTEGER provider_id FK,UK
        TEXT source_category_key UK
        TEXT source_category_name
        INTEGER category_id FK
    }

    products {
        INTEGER id PK
        INTEGER provider_id FK,UK
        TEXT source_product_id UK
        TEXT source_category_raw
        INTEGER auto_category_id FK
        INTEGER manual_category_id FK
        INTEGER effective_category_id FK
    }

    categories |o--o{ categories : "parent_id"
    categories ||--o{ source_category_mappings : "default_target"
    categories ||--o{ products : "auto_category_id"
    categories |o--o{ products : "manual_category_id"
    categories ||--o{ products : "effective_category_id"
```

---

## 4. Focused Diagram 3: Price Management

```mermaid
erDiagram
    products {
        INTEGER id PK
        INTEGER reference_price_vnd
        TEXT reference_price_scope
        TEXT reference_store_code
        TEXT price_observed_at
        TEXT price_changed_at
    }

    branches {
        INTEGER id PK
        TEXT source_branch_id UK
        TEXT name
    }

    manual_branch_prices {
        INTEGER id PK
        INTEGER product_id FK,UK
        INTEGER branch_id FK,UK
        INTEGER price_vnd
        TEXT note
        TEXT observed_at
    }

    product_price_history {
        INTEGER id PK
        INTEGER product_id FK
        INTEGER sync_run_id FK
        TEXT event_type
        INTEGER price_vnd
        INTEGER previous_price_vnd
        TEXT observed_at
    }

    sync_runs {
        INTEGER id PK
        TEXT execution_status
        TEXT completed_at
    }

    products ||--o{ manual_branch_prices : "manual_overrides"
    branches ||--o{ manual_branch_prices : "branch_scope"
    products ||--o{ product_price_history : "12m_history"
    sync_runs ||--o{ product_price_history : "captured_in"
```

---

## 5. Focused Diagram 4: Shopping Planner

```mermaid
erDiagram
    branches {
        INTEGER id PK
        TEXT name
    }

    products {
        INTEGER id PK
        TEXT normalized_name
        INTEGER reference_price_vnd
    }

    shopping_lists {
        INTEGER id PK
        TEXT name
        INTEGER branch_id FK
        TEXT status
        TEXT started_at
        TEXT completed_at
    }

    shopping_list_items {
        INTEGER id PK
        INTEGER shopping_list_id FK
        INTEGER product_id FK
        TEXT item_type
        TEXT name_snapshot
        TEXT quantity_mode
        INTEGER quantity_scaled
        INTEGER estimated_unit_price_vnd
        TEXT price_source
        INTEGER is_price_manually_edited
        INTEGER is_collected
    }

    branches ||--o{ shopping_lists : "intended_branch"
    shopping_lists ||--o{ shopping_list_items : "items"
    products |o--o{ shopping_list_items : "optional_catalog_ref"
```

---

## 6. Focused Diagram 5: Synchronization and Audit

```mermaid
erDiagram
    providers {
        INTEGER id PK
        TEXT code UK
        TEXT name
    }

    sync_runs {
        INTEGER id PK
        INTEGER provider_id FK
        TEXT trigger_type
        TEXT execution_status
        TEXT feed_quality
        INTEGER raw_record_count
        INTEGER unique_product_count
        INTEGER duplicate_record_count
        INTEGER conflict_count
        INTEGER price_change_count
        INTEGER retention_deleted_count
        TEXT started_at
        TEXT completed_at
    }

    sync_conflicts {
        INTEGER id PK
        INTEGER sync_run_id FK
        INTEGER provider_id FK
        TEXT source_product_id
        INTEGER product_id FK
        TEXT conflict_field
        TEXT conflicting_values_json
        TEXT resolution_action
        TEXT resolved_value
    }

    products {
        INTEGER id PK
        TEXT source_product_id UK
        TEXT last_seen_at
        TEXT lifecycle_status
    }

    providers ||--o{ sync_runs : "runs"
    providers ||--o{ sync_conflicts : "conflicts"
    sync_runs ||--o{ sync_conflicts : "records"
    products |o--o{ sync_conflicts : "linked_product"
```
