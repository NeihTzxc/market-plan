"""Initial seed execution, idempotency, and manual-edit preservation tests."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.models import AppSettings, Branch, Category, Provider, SourceCategoryMapping
from app.database.seed import (
    GO_SOURCE_CATEGORY_MAPPINGS,
    INITIAL_CATEGORIES,
    seed_initial_data,
)


def test_seed_initial_data_is_idempotent_and_preserves_manual_changes(
    db_session: Session,
) -> None:
    """Running seed repeatedly must not duplicate rows or overwrite manual edits."""
    first = seed_initial_data(db_session)
    db_session.commit()

    assert first.providers_created == 1
    assert first.categories_created == len(INITIAL_CATEGORIES)
    assert first.source_mappings_created == len(GO_SOURCE_CATEGORY_MAPPINGS)
    assert first.settings_created == 1

    # Verify default safe settings (BLK-01/OQ-13: show_remote_images defaults to False)
    settings_row = db_session.get(AppSettings, 1)
    assert settings_row is not None
    assert settings_row.show_remote_images is False
    assert settings_row.default_catalog_sort == "relevance"

    # Simulate user modifying settings, renaming a category, and editing a source mapping
    provider = db_session.scalar(select(Provider).where(Provider.code == "go_market"))
    assert provider is not None
    branch = Branch(provider_id=provider.id, source_branch_id="18", name="GO! NHA TRANG")
    db_session.add(branch)
    db_session.flush()

    settings_row.default_branch_id = branch.id
    settings_row.default_catalog_sort = "price_asc"

    fresh_milk = db_session.scalar(select(Category).where(Category.code == "CAT-03-01"))
    assert fresh_milk is not None
    fresh_milk.name = "Sữa tươi (Đã chỉnh sửa)"

    mapping = db_session.scalar(
        select(SourceCategoryMapping).where(SourceCategoryMapping.source_category_key == "4258")
    )
    assert mapping is not None
    mapping.category_id = fresh_milk.id
    db_session.commit()

    # Re-run seed
    second = seed_initial_data(db_session)
    db_session.commit()

    assert second.providers_created == 0
    assert second.categories_created == 0
    assert second.source_mappings_created == 0
    assert second.settings_created == 0

    # Verify totals unchanged and manual modifications preserved
    assert db_session.scalar(select(func.count(Provider.id))) == 1
    assert db_session.scalar(select(func.count(Category.id))) == len(INITIAL_CATEGORIES)
    assert db_session.scalar(select(func.count(SourceCategoryMapping.id))) == len(
        GO_SOURCE_CATEGORY_MAPPINGS
    )

    reloaded_settings = db_session.get(AppSettings, 1)
    assert reloaded_settings is not None
    assert reloaded_settings.default_branch_id == branch.id
    assert reloaded_settings.default_catalog_sort == "price_asc"

    reloaded_milk = db_session.scalar(select(Category).where(Category.code == "CAT-03-01"))
    assert reloaded_milk is not None
    assert reloaded_milk.name == "Sữa tươi (Đã chỉnh sửa)"

    reloaded_mapping = db_session.scalar(
        select(SourceCategoryMapping).where(SourceCategoryMapping.source_category_key == "4258")
    )
    assert reloaded_mapping is not None
    assert reloaded_mapping.category_id == fresh_milk.id
