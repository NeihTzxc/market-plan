"""Database constraint, FK, CHECK, partial unique, and lock enforcement tests."""

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.base import utc_now
from app.database.models import (
    AppSettings,
    Branch,
    Category,
    ManualBranchPrice,
    Product,
    ProductPriceHistory,
    Provider,
    ShoppingList,
    ShoppingListItem,
    SyncRun,
)


def _create_base_fixtures(session: Session) -> tuple[Provider, Branch, Category, Category]:
    provider = Provider(
        code="go_market", name="GO! Vietnam", base_url="https://sieuthi-go.vn", is_active=True
    )
    session.add(provider)
    session.flush()

    branch = Branch(
        provider_id=provider.id,
        source_branch_id="18",
        source_site_code="130",
        name="GO! NHA TRANG",
    )
    cat_auto = Category(
        code="CAT-00",
        slug="chua-phan-loai",
        name="Chưa phân loại",
        sort_order=999,
        is_system_fallback=True,
    )
    cat_manual = Category(
        code="CAT-03-01",
        slug="sua-tuoi",
        name="Sữa tươi",
        sort_order=10,
        is_system_fallback=False,
    )
    session.add_all([branch, cat_auto, cat_manual])
    session.flush()
    return provider, branch, cat_auto, cat_manual


def test_duplicate_provider_branch_and_product_identities_rejected(db_session: Session) -> None:
    provider, _, cat_auto, _ = _create_base_fixtures(db_session)
    db_session.commit()

    # Duplicate provider code
    db_session.add(Provider(code="go_market", name="Dup", base_url="https://example.invalid"))
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Duplicate provider-scoped branch identity
    db_session.add(Branch(provider_id=provider.id, source_branch_id="18", name="Dup Branch"))
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Duplicate provider-scoped product identity
    db_session.add(
        Product(
            provider_id=provider.id,
            source_product_id="892001",
            source_name="Milk A",
            normalized_name="Milk A",
            auto_category_id=cat_auto.id,
            manual_category_id=None,
            effective_category_id=cat_auto.id,
        )
    )
    db_session.commit()

    db_session.add(
        Product(
            provider_id=provider.id,
            source_product_id="892001",
            source_name="Milk A Dup",
            normalized_name="Milk A Dup",
            auto_category_id=cat_auto.id,
            manual_category_id=None,
            effective_category_id=cat_auto.id,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_invalid_foreign_key_rejected(db_session: Session) -> None:
    db_session.add(Branch(provider_id=99999, source_branch_id="1", name="Orphan"))
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_product_lifecycle_availability_price_and_effective_category_checks(
    db_session: Session,
) -> None:
    provider, _, cat_auto, cat_manual = _create_base_fixtures(db_session)
    db_session.commit()

    # Invalid lifecycle_status (TQ-07 allows ONLY ACTIVE / INACTIVE)
    db_session.add(
        Product(
            provider_id=provider.id,
            source_product_id="p-bad-life",
            source_name="Bad Life",
            normalized_name="Bad Life",
            auto_category_id=cat_auto.id,
            effective_category_id=cat_auto.id,
            lifecycle_status="missing_from_feed",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Invalid reference_availability
    db_session.add(
        Product(
            provider_id=provider.id,
            source_product_id="p-bad-avail",
            source_name="Bad Avail",
            normalized_name="Bad Avail",
            auto_category_id=cat_auto.id,
            effective_category_id=cat_auto.id,
            reference_availability="low_stock",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Negative reference_price_vnd
    db_session.add(
        Product(
            provider_id=provider.id,
            source_product_id="p-neg-price",
            source_name="Neg Price",
            normalized_name="Neg Price",
            auto_category_id=cat_auto.id,
            effective_category_id=cat_auto.id,
            reference_price_vnd=-100,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Inconsistent effective_category_id when manual_category_id is NULL
    db_session.add(
        Product(
            provider_id=provider.id,
            source_product_id="p-bad-eff-null",
            source_name="Bad Eff Null",
            normalized_name="Bad Eff Null",
            auto_category_id=cat_auto.id,
            manual_category_id=None,
            effective_category_id=cat_manual.id,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Inconsistent effective_category_id when manual_category_id is set
    db_session.add(
        Product(
            provider_id=provider.id,
            source_product_id="p-bad-eff-manual",
            source_name="Bad Eff Manual",
            normalized_name="Bad Eff Manual",
            auto_category_id=cat_auto.id,
            manual_category_id=cat_manual.id,
            effective_category_id=cat_auto.id,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Valid manual override succeeds
    valid_product = Product(
        provider_id=provider.id,
        source_product_id="p-valid",
        source_name="Dalatmilk",
        normalized_name="Dalatmilk",
        auto_category_id=cat_auto.id,
        manual_category_id=cat_manual.id,
        effective_category_id=cat_manual.id,
        lifecycle_status="ACTIVE",
        reference_price_vnd=407000,
        extra_attributes_json='{"origin": "Vietnam"}',
    )
    db_session.add(valid_product)
    db_session.commit()
    assert valid_product.id is not None


def test_shopping_list_item_quantities_and_duplicate_catalog_uniqueness(
    db_session: Session,
) -> None:
    provider, branch, cat_auto, _ = _create_base_fixtures(db_session)
    product = Product(
        provider_id=provider.id,
        source_product_id="892001",
        source_name="Milk Carton",
        normalized_name="Milk Carton",
        auto_category_id=cat_auto.id,
        effective_category_id=cat_auto.id,
    )
    shopping_list = ShoppingList(name="Weekly Trip", branch_id=branch.id, status="DRAFT")
    db_session.add_all([product, shopping_list])
    db_session.commit()

    # Packaged item with fractional quantity (1500) must fail
    db_session.add(
        ShoppingListItem(
            shopping_list_id=shopping_list.id,
            product_id=product.id,
            item_type="catalog",
            name_snapshot="Milk Carton",
            quantity_mode="packaged",
            quantity_scaled=1500,
            estimated_unit_price_vnd=407000,
            price_source="reference",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Valid packaged catalog item (1000 = 1 unit)
    db_session.add(
        ShoppingListItem(
            shopping_list_id=shopping_list.id,
            product_id=product.id,
            item_type="catalog",
            name_snapshot="Milk Carton",
            quantity_mode="packaged",
            quantity_scaled=1000,
            estimated_unit_price_vnd=407000,
            price_source="reference",
        )
    )
    db_session.commit()

    # Duplicate catalog item in same shopping list rejected by partial unique index
    db_session.add(
        ShoppingListItem(
            shopping_list_id=shopping_list.id,
            product_id=product.id,
            item_type="catalog",
            name_snapshot="Milk Carton",
            quantity_mode="packaged",
            quantity_scaled=1000,
            estimated_unit_price_vnd=407000,
            price_source="reference",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Multiple manual non-catalog weight items (1375 = 1.375 kg) are allowed
    db_session.add_all(
        [
            ShoppingListItem(
                shopping_list_id=shopping_list.id,
                product_id=None,
                item_type="manual",
                name_snapshot="Thịt ba rọi",
                quantity_mode="weight",
                quantity_scaled=1375,
                estimated_unit_price_vnd=145000,
                price_source="manual_item",
            ),
            ShoppingListItem(
                shopping_list_id=shopping_list.id,
                product_id=None,
                item_type="manual",
                name_snapshot="Rau cải xanh",
                quantity_mode="weight",
                quantity_scaled=500,
                estimated_unit_price_vnd=None,
                price_source="unknown",
            ),
        ]
    )
    db_session.commit()


def test_singleton_app_settings_and_concurrent_sync_lock(db_session: Session) -> None:
    provider, branch, cat_auto, _ = _create_base_fixtures(db_session)
    db_session.commit()

    # Singleton app_settings rejects id != 1
    db_session.add(AppSettings(id=2, show_remote_images=False))
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    db_session.add(AppSettings(id=1, default_branch_id=branch.id, show_remote_images=False))
    db_session.commit()

    # Concurrent RUNNING sync runs for same provider rejected by partial unique index
    run1 = SyncRun(provider_id=provider.id, execution_status="RUNNING")
    db_session.add(run1)
    db_session.commit()

    db_session.add(SyncRun(provider_id=provider.id, execution_status="RUNNING"))
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Completed run allows starting another run
    run1.execution_status = "SUCCESS"
    run1.completed_at = utc_now()
    db_session.commit()

    run2 = SyncRun(provider_id=provider.id, execution_status="RUNNING")
    db_session.add(run2)
    db_session.commit()

    # ManualBranchPrice & ProductPriceHistory non-negative price checks
    product = Product(
        provider_id=provider.id,
        source_product_id="p-price",
        source_name="Item",
        normalized_name="Item",
        auto_category_id=cat_auto.id,
        effective_category_id=cat_auto.id,
    )
    db_session.add(product)
    db_session.commit()

    db_session.add(ManualBranchPrice(product_id=product.id, branch_id=branch.id, price_vnd=-1))
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Price history 'change' event with equal previous price rejected
    db_session.add(
        ProductPriceHistory(
            product_id=product.id,
            sync_run_id=run1.id,
            event_type="change",
            price_vnd=407000,
            previous_price_vnd=407000,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()
