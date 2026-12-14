"""Central ORM model registry for Alembic metadata discovery."""

from app.modules.catalog.models import Product
from app.modules.categories.models import Category, SourceCategoryMapping
from app.modules.pricing.models import ManualBranchPrice, ProductPriceHistory
from app.modules.providers.models import Branch, Provider
from app.modules.settings.models import AppSettings
from app.modules.shopping.models import ShoppingList, ShoppingListItem
from app.modules.sync.models import SyncConflict, SyncRun

__all__ = [
    "AppSettings",
    "Branch",
    "Category",
    "ManualBranchPrice",
    "Product",
    "ProductPriceHistory",
    "Provider",
    "ShoppingList",
    "ShoppingListItem",
    "SourceCategoryMapping",
    "SyncConflict",
    "SyncRun",
]
