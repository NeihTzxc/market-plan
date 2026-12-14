"""Explicit, idempotent initial reference data seed for MarketPlan V1.0.

Seeds only approved baseline data (no live network requests, no product catalog import):
1. GO! Vietnam provider (BD-07).
2. Approved 2-level internal Vietnamese grocery taxonomy + CAT-00 fallback (BD-03, OQ-01).
3. Verified GO! google_product_category source mappings (FR-04-02).
4. Singleton app_settings row with show_remote_images=False (TQ-15, BLK-01/OQ-13).

Running this seed repeatedly never creates duplicates and never overwrites
existing manually modified settings, categories, or mappings.
"""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import (
    AppSettings,
    Category,
    Provider,
    SourceCategoryMapping,
)
from app.database.session import SessionLocal


@dataclass(frozen=True)
class SeedResult:
    """Summary of records created during a seed execution."""

    providers_created: int
    categories_created: int
    source_mappings_created: int
    settings_created: int


# Approved 2-level taxonomy from docs/requirements/product-taxonomy.md
# Tuple format: (code, slug, name, parent_code, sort_order, is_system_fallback)
INITIAL_CATEGORIES: tuple[tuple[str, str, str, str | None, int, bool], ...] = (
    # System fallback
    ("CAT-00", "chua-phan-loai", "Chưa phân loại", None, 999, True),
    # Level 1 categories
    ("CAT-01", "thit-ca-trung-hai-san", "Thịt, Cá, Trứng & Hải sản", None, 10, False),
    ("CAT-02", "rau-cu-nam-trai-cay", "Rau, Củ, Nấm & Trái cây", None, 20, False),
    ("CAT-03", "sua-che-pham-sua", "Sữa & Chế phẩm sữa", None, 30, False),
    ("CAT-04", "do-uong-giai-khat", "Đồ uống & Giải khát", None, 40, False),
    ("CAT-05", "gao-mi-bun-ngu-coc", "Gạo, Mì, Bún & Ngũ cốc", None, 50, False),
    ("CAT-06", "dau-an-nuoc-cham-gia-vi", "Dầu ăn, Nước chấm & Gia vị", None, 60, False),
    (
        "CAT-07",
        "thuc-pham-dong-mat-che-bien-san",
        "Thực phẩm đông mát & Chế biến sẵn",
        None,
        70,
        False,
    ),
    ("CAT-08", "banh-mi-banh-keo", "Bánh mì & Bánh kẹo", None, 80, False),
    ("CAT-09", "cham-soc-ca-nhan", "Chăm sóc cá nhân", None, 90, False),
    ("CAT-10", "cham-soc-nha-cua-giay", "Chăm sóc nhà cửa & Giấy", None, 100, False),
    ("CAT-11", "me-va-be", "Mẹ & Bé", None, 110, False),
    ("CAT-12", "do-dung-gia-dinh-nha-bep", "Đồ dùng gia đình & Nhà bếp", None, 120, False),
    ("CAT-13", "thoi-trang-thu-cung-khac", "Thời trang, Thú cưng & Khác", None, 130, False),
    # Level 2 – CAT-01
    ("CAT-01-01", "thit-heo", "Thịt heo", "CAT-01", 10, False),
    ("CAT-01-02", "thit-bo", "Thịt bò", "CAT-01", 20, False),
    ("CAT-01-03", "thit-gia-cam", "Thịt gia cầm", "CAT-01", 30, False),
    ("CAT-01-04", "ca-thuy-hai-san", "Cá & Thủy hải sản", "CAT-01", 40, False),
    ("CAT-01-05", "trung-cac-loai", "Trứng các loại", "CAT-01", 50, False),
    # Level 2 – CAT-02
    ("CAT-02-01", "rau-xanh", "Rau xanh", "CAT-02", 10, False),
    ("CAT-02-02", "cu-qua-nam", "Củ, quả & Nấm", "CAT-02", 20, False),
    ("CAT-02-03", "trai-cay-tuoi", "Trái cây tươi", "CAT-02", 30, False),
    # Level 2 – CAT-03
    ("CAT-03-01", "sua-tuoi", "Sữa tươi", "CAT-03", 10, False),
    ("CAT-03-02", "sua-chua-an-uong", "Sữa chua ăn & uống", "CAT-03", 20, False),
    ("CAT-03-03", "sua-hat-sua-dau-nanh", "Sữa hạt & Sữa đậu nành", "CAT-03", 30, False),
    ("CAT-03-04", "sua-dac-kem-dac", "Sữa đặc & Kem đặc", "CAT-03", 40, False),
    ("CAT-03-05", "sua-lua-mach-sua-cacao", "Sữa lúa mạch & Sữa cacao", "CAT-03", 50, False),
    (
        "CAT-03-06",
        "sua-bot-dinh-duong-pha-san",
        "Sữa bột & Dinh dưỡng pha sẵn",
        "CAT-03",
        60,
        False,
    ),
    ("CAT-03-07", "pho-mai-bo", "Phô mai & Bơ", "CAT-03", 70, False),
    # Level 2 – CAT-04
    ("CAT-04-01", "nuoc-suoi-nuoc-khoang", "Nước suối & Nước khoáng", "CAT-04", 10, False),
    ("CAT-04-02", "nuoc-ngot-tra-dong-chai", "Nước ngọt & Trà đóng chai", "CAT-04", 20, False),
    ("CAT-04-03", "nuoc-ep-sua-trai-cay", "Nước ép & Sữa trái cây", "CAT-04", 30, False),
    (
        "CAT-04-04",
        "nuoc-yen-thuc-uong-dinh-duong",
        "Nước yến & Thức uống dinh dưỡng",
        "CAT-04",
        40,
        False,
    ),
    ("CAT-04-05", "ca-phe-tra-pha-che", "Cà phê & Trà pha chế", "CAT-04", 50, False),
    ("CAT-04-06", "bia-do-uong-co-con", "Bia & Đồ uống có cồn", "CAT-04", 60, False),
    # Level 2 – CAT-05
    ("CAT-05-01", "gao-nep", "Gạo & Nếp", "CAT-05", 10, False),
    ("CAT-05-02", "mi-an-lien", "Mì ăn liền", "CAT-05", 20, False),
    ("CAT-05-03", "bun-pho-mien-hu-tieu", "Bún, Phở, Miến & Hủ tiếu", "CAT-05", 30, False),
    ("CAT-05-04", "bot-ngu-coc-yen-mach", "Bột ngũ cốc & Yến mạch", "CAT-05", 40, False),
    ("CAT-05-05", "bot-lam-banh-bot-che-bien", "Bột làm bánh & Bột chế biến", "CAT-05", 50, False),
    # Level 2 – CAT-06
    ("CAT-06-01", "dau-an", "Dầu ăn", "CAT-06", 10, False),
    (
        "CAT-06-02",
        "nuoc-mam-nuoc-tuong-tuong-ot",
        "Nước mắm, Nước tương & Tương ớt",
        "CAT-06",
        20,
        False,
    ),
    (
        "CAT-06-03",
        "hat-nem-duong-muoi-bot-ngot",
        "Hạt nêm, Đường, Muối & Bột ngọt",
        "CAT-06",
        30,
        False,
    ),
    ("CAT-06-04", "gia-vi-nem-san-xot", "Gia vị nêm sẵn & Xốt", "CAT-06", 40, False),
    # Level 2 – CAT-07
    ("CAT-07-01", "xuc-xich-cha-do-nguoi", "Xúc xích, Chả & Đồ nguội", "CAT-07", 10, False),
    ("CAT-07-02", "thuc-pham-dong-lanh", "Thực phẩm đông lạnh", "CAT-07", 20, False),
    ("CAT-07-03", "do-hop-thuc-pham-kho", "Đồ hộp & Thực phẩm khô", "CAT-07", 30, False),
    ("CAT-07-04", "mon-an-nhanh-che-bien-san", "Món ăn nhanh & Chế biến sẵn", "CAT-07", 40, False),
    ("CAT-07-05", "kim-chi-do-muoi-chua", "Kim chi & Đồ muối chua", "CAT-07", 50, False),
    # Level 2 – CAT-08
    ("CAT-08-01", "banh-mi-banh-tuoi", "Bánh mì & Bánh tươi", "CAT-08", 10, False),
    (
        "CAT-08-02",
        "banh-quy-banh-xop-banh-bong-lan",
        "Bánh quy, Bánh xốp & Bánh bông lan",
        "CAT-08",
        20,
        False,
    ),
    ("CAT-08-03", "snack-hat-dinh-duong", "Snack & Hạt dinh dưỡng", "CAT-08", 30, False),
    ("CAT-08-04", "keo-socola", "Kẹo & Sôcôla", "CAT-08", 40, False),
    # Level 2 – CAT-09
    ("CAT-09-01", "dau-goi-dau-xa", "Dầu gội & Dầu xả", "CAT-09", 10, False),
    ("CAT-09-02", "sua-tam-xa-phong", "Sữa tắm & Xà phòng", "CAT-09", 20, False),
    ("CAT-09-03", "cham-soc-da-mat", "Chăm sóc da mặt", "CAT-09", 30, False),
    ("CAT-09-04", "cham-soc-rang-mieng", "Chăm sóc răng miệng", "CAT-09", 40, False),
    (
        "CAT-09-05",
        "ve-sinh-ca-nhan-bang-ve-sinh",
        "Vệ sinh cá nhân & Băng vệ sinh",
        "CAT-09",
        50,
        False,
    ),
    # Level 2 – CAT-10
    ("CAT-10-01", "giat-giu-xa-vai", "Giặt giũ & Xả vải", "CAT-10", 10, False),
    ("CAT-10-02", "rua-chen-tay-rua", "Rửa chén & Tẩy rửa", "CAT-10", 20, False),
    ("CAT-10-03", "khan-giay-giay-ve-sinh", "Khăn giấy & Giấy vệ sinh", "CAT-10", 30, False),
    ("CAT-10-04", "khu-mui-diet-con-trung", "Khử mùi & Diệt côn trùng", "CAT-10", 40, False),
    # Level 2 – CAT-11
    ("CAT-11-01", "ta-bim-cho-be", "Tã & Bỉm cho bé", "CAT-11", 10, False),
    ("CAT-11-02", "cham-soc-ve-sinh-cho-be", "Chăm sóc & Vệ sinh cho bé", "CAT-11", 20, False),
    ("CAT-11-03", "binh-sua-phu-kien", "Bình sữa & Phụ kiện", "CAT-11", 30, False),
    # Level 2 – CAT-12
    ("CAT-12-01", "do-dung-nha-bep", "Đồ dùng nhà bếp", "CAT-12", 10, False),
    ("CAT-12-02", "do-dung-gia-dinh-luu-tru", "Đồ dùng gia đình & Lưu trữ", "CAT-12", 20, False),
    ("CAT-12-03", "do-dien-gia-dung", "Đồ điện gia dụng", "CAT-12", 30, False),
    # Level 2 – CAT-13
    ("CAT-13-01", "thoi-trang", "Thời trang", "CAT-13", 10, False),
    ("CAT-13-02", "cham-soc-thu-cung", "Chăm sóc thú cưng", "CAT-13", 20, False),
    ("CAT-13-03", "hoa-tuoi-hat-giong", "Hoa tươi & Hạt giống", "CAT-13", 30, False),
    ("CAT-13-04", "qua-tang-hang-theo-mua", "Quà tặng & Hàng theo mùa", "CAT-13", 40, False),
)

# Verified GO! Vietnam google_product_category default mappings from Phase 02 & product-taxonomy.md
# Tuple format: (source_category_key, source_category_name, target_category_code)
GO_SOURCE_CATEGORY_MAPPINGS: tuple[tuple[str, str, str], ...] = (
    ("4253", "Thịt Các Loại", "CAT-01"),
    ("4254", "Thủy Hải Sản (thuy-hai-san)", "CAT-01-04"),
    ("4260", "Trứng (trung)", "CAT-01-05"),
    ("4272", "Rau Củ - Nấm (rau-cu-nam)", "CAT-02"),
    ("4267", "Trái Cây (trai-cay)", "CAT-02-03"),
    ("4258", "Sữa Các Loại (sua-cac-loai)", "CAT-03"),
    ("432", "Sữa Dinh Dưỡng / Trẻ Em", "CAT-03-06"),
    ("423", "Đồ Uống Các Loại (do-uong-cac-loai)", "CAT-04"),
    ("499654", "Bia & Đồ Uống Có Cồn", "CAT-04-06"),
    ("4286", "Gạo - Mì - Bún (gao-mi-bun)", "CAT-05"),
    ("4296", "Nguyên Liệu - Gia Vị (nguyen-lieu-gia-vi)", "CAT-06"),
    ("4248", "Thực Phẩm Đông Mát & Chế Biến Sẵn", "CAT-07"),
    ("4264", "Bánh Mì (banh-mi)", "CAT-08-01"),
    ("4302", "Bánh Kẹo Các Loại (banh-keo-cac-loai)", "CAT-08"),
    ("495", "Chăm Sóc Cá Nhân (cham-soc-ca-nhan)", "CAT-09"),
    ("2333", "Chăm Sóc Nhà Cửa (cham-soc-nha-cua)", "CAT-10"),
    ("2364", "Khăn Giấy - Vệ Sinh (khan-giay-ve-sinh)", "CAT-10-03"),
    ("536", "Chăm Sóc Cho Bé (cham-soc-cho-be)", "CAT-11"),
    ("626", "Đồ Dùng Gia Đình (do-dung-gia-dinh)", "CAT-12-02"),
    ("666", "Đồ Dùng Nhà Bếp (do-dung-nha-bep)", "CAT-12-01"),
    ("2268", "Đồ Điện Gia Dụng (do-dien-gia-dung)", "CAT-12-03"),
    ("166", "Thời Trang (thoi-trang)", "CAT-13-01"),
    ("2", "Chăm Sóc Thú Cưng (cham-soc-thu-cung)", "CAT-13-02"),
    ("3426", "Hoa Tươi - Hạt Giống (hoa-tuoi-hat-giong)", "CAT-13-03"),
    ("922", "Quà Tặng & Hàng Theo Mùa (gio-qua-tet / uu-dai-giang-sinh)", "CAT-13-04"),
)


def seed_initial_data(session: Session) -> SeedResult:
    """Insert missing initial reference records without overwriting existing rows."""
    providers_created = 0
    categories_created = 0
    mappings_created = 0
    settings_created = 0

    # 1. GO! Vietnam provider (natural key: code)
    go_provider = session.scalar(select(Provider).where(Provider.code == "go_market"))
    if go_provider is None:
        go_provider = Provider(
            code="go_market",
            name="GO! Vietnam",
            base_url="https://sieuthi-go.vn",
            is_active=True,
        )
        session.add(go_provider)
        session.flush()
        providers_created += 1

    # 2. Categories (natural key: code; roots first, then children)
    existing_categories = {cat.code: cat for cat in session.scalars(select(Category)).all()}
    for code, slug, name, parent_code, sort_order, is_fallback in INITIAL_CATEGORIES:
        if code in existing_categories:
            continue
        parent_id = existing_categories[parent_code].id if parent_code is not None else None
        category = Category(
            parent_id=parent_id,
            code=code,
            slug=slug,
            name=name,
            sort_order=sort_order,
            is_active=True,
            is_system_fallback=is_fallback,
        )
        session.add(category)
        session.flush()
        existing_categories[code] = category
        categories_created += 1

    # 3. GO! source category mappings (natural key: (provider_id, source_category_key))
    existing_mapping_keys = set(
        session.scalars(
            select(SourceCategoryMapping.source_category_key).where(
                SourceCategoryMapping.provider_id == go_provider.id
            )
        ).all()
    )
    for source_key, source_name, target_cat_code in GO_SOURCE_CATEGORY_MAPPINGS:
        if source_key in existing_mapping_keys:
            continue
        target_cat = existing_categories[target_cat_code]
        session.add(
            SourceCategoryMapping(
                provider_id=go_provider.id,
                source_category_key=source_key,
                source_category_name=source_name,
                category_id=target_cat.id,
            )
        )
        mappings_created += 1

    # 4. Singleton app_settings (id = 1)
    existing_settings = session.get(AppSettings, 1)
    if existing_settings is None:
        session.add(
            AppSettings(
                id=1,
                default_branch_id=None,
                show_remote_images=False,
                default_catalog_sort="relevance",
            )
        )
        settings_created += 1

    session.flush()
    return SeedResult(
        providers_created=providers_created,
        categories_created=categories_created,
        source_mappings_created=mappings_created,
        settings_created=settings_created,
    )


def main() -> None:
    """CLI entrypoint for `python -m app.database.seed`."""
    with SessionLocal() as session:
        result = seed_initial_data(session)
        session.commit()
    print(
        "Seed complete: "
        f"providers_created={result.providers_created}, "
        f"categories_created={result.categories_created}, "
        f"source_mappings_created={result.source_mappings_created}, "
        f"settings_created={result.settings_created}"
    )


if __name__ == "__main__":
    main()
