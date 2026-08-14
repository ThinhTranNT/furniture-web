import importlib.util
from decimal import Decimal
from pathlib import Path

from app.seed import seed_prices


MIGRATION_PATH = Path(__file__).parents[1] / "alembic" / "versions" / "003_catalog_pricing_and_new_status.py"
SPEC = importlib.util.spec_from_file_location("catalog_pricing_migration", MIGRATION_PATH)
MIGRATION = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(MIGRATION)

DESCRIPTION_MIGRATION_PATH = Path(__file__).parents[1] / "alembic" / "versions" / "005_remove_prices_from_descriptions.py"
DESCRIPTION_SPEC = importlib.util.spec_from_file_location("description_price_migration", DESCRIPTION_MIGRATION_PATH)
DESCRIPTION_MIGRATION = importlib.util.module_from_spec(DESCRIPTION_SPEC)
assert DESCRIPTION_SPEC.loader
DESCRIPTION_SPEC.loader.exec_module(DESCRIPTION_MIGRATION)

USD_MIGRATION_PATH = Path(__file__).parents[1] / "alembic" / "versions" / "006_prices_to_usd.py"
USD_SPEC = importlib.util.spec_from_file_location("usd_price_migration", USD_MIGRATION_PATH)
USD_MIGRATION = importlib.util.module_from_spec(USD_SPEC)
assert USD_SPEC.loader
USD_SPEC.loader.exec_module(USD_MIGRATION)

ENGLISH_MIGRATION_PATH = Path(__file__).parents[1] / "alembic" / "versions" / "007_product_english_content.py"
ENGLISH_SPEC = importlib.util.spec_from_file_location("english_content_migration", ENGLISH_MIGRATION_PATH)
ENGLISH_MIGRATION = importlib.util.module_from_spec(ENGLISH_SPEC)
assert ENGLISH_SPEC.loader
ENGLISH_SPEC.loader.exec_module(ENGLISH_MIGRATION)

TRANSLATION_MIGRATION_PATH = Path(__file__).parents[1] / "alembic" / "versions" / "012_product_translations_source.py"
TRANSLATION_SPEC = importlib.util.spec_from_file_location("translation_source_migration", TRANSLATION_MIGRATION_PATH)
TRANSLATION_MIGRATION = importlib.util.module_from_spec(TRANSLATION_SPEC)
assert TRANSLATION_SPEC.loader
TRANSLATION_SPEC.loader.exec_module(TRANSLATION_MIGRATION)


def test_discount_ranges_rounding_and_variant_restore():
    assert 20 <= MIGRATION._discount_rate(3, Decimal("12000000")) <= 30
    assert 15 <= MIGRATION._discount_rate(3, Decimal("30000000")) <= 25
    assert 10 <= MIGRATION._discount_rate(3, Decimal("60000000")) <= 18

    sale_price = MIGRATION._rounded_sale_price(Decimal("30000000"), 17)
    assert sale_price == Decimal("24900000")
    assert sale_price % Decimal("100000") == 0

    original = {"variants": [{"variant_name": "1m8", "price": 10000000}]}
    migrated = MIGRATION._migrate_specs(original, Decimal(3), True, 17)
    assert migrated["variants"][0] == {
        "variant_name": "1m8",
        "price": 24900000,
        "original_price": 30000000,
    }
    assert MIGRATION._restore_specs(migrated) == original


def test_seed_catalog_matches_discount_target():
    prices = [seed_prices(Decimal("1000000"), number) for number in range(1, 11)]

    assert sum(original_price is not None for _, original_price in prices) == 7
    assert all(price < original_price for price, original_price in prices if original_price is not None)
    assert all(price % 10 == 9 for pair in prices for price in pair if price is not None)


def test_vnd_prices_convert_to_rounded_usd_ending_in_nine():
    assert USD_MIGRATION._to_usd(Decimal("7280000")) == Decimal("279")
    assert USD_MIGRATION._to_usd(Decimal("7540000")) == Decimal("289")
    assert USD_MIGRATION._to_usd(Decimal("7800000")) == Decimal("299")

    specs = {"variants": [{"price": 7280000, "original_price": 7800000}]}
    assert USD_MIGRATION._convert_specs(specs, USD_MIGRATION._to_usd) == {
        "variants": [{"price": 279, "original_price": 299}]
    }


def test_warranty_values_are_migrated_to_english():
    assert ENGLISH_MIGRATION._translate_warranty("5 năm") == "5 years"
    assert ENGLISH_MIGRATION._translate_warranty("12 tháng (tất cả chi tiết, tận nơi)") == (
        "12 months (all components, on-site)"
    )


def test_translation_migration_normalizes_warranty_and_variants_reversibly():
    assert TRANSLATION_MIGRATION.rename_spec_key(
        {"Bảo hành": "5 năm", "warranty": "keep"}, "Bảo hành", "warranty"
    ) == {"warranty": "keep"}

    specs, names = TRANSLATION_MIGRATION.normalize_variants({
        "variants": [
            {"variant_name": "Lớn", "price": 299},
            {"variant_name": "Nhỏ", "price": 199, "original_price": 229},
        ]
    })
    assert specs == {"variants": [
        {"code": "v1", "price": 299},
        {"code": "v2", "price": 199, "original_price": 229},
    ]}
    assert names == {"v1": "Lớn", "v2": "Nhỏ"}
    restored = TRANSLATION_MIGRATION.restore_variant_names(specs, names)
    assert [variant["variant_name"] for variant in restored["variants"]] == ["Lớn", "Nhỏ"]


def test_translation_migration_reports_trimmed_slug_collisions():
    class Result:
        def mappings(self):
            return self

        def all(self):
            return [{
                "language_code": "en",
                "normalized_slug": "chair",
                "row_count": 2,
                "product_ids": [10, 20],
            }]

    class Connection:
        def execute(self, _statement):
            return Result()

    try:
        TRANSLATION_MIGRATION.assert_no_trimmed_slug_collisions(Connection())
    except RuntimeError as exc:
        assert "en:'chair' (products 10,20)" in str(exc)
        assert "Resolve these slugs" in str(exc)
    else:
        raise AssertionError("Expected normalized slug collision to stop the migration")


def test_strip_price_lines_keeps_product_details():
    description = """Ghế sofa góc 2m4 x 1m6 GHQ22 Broy da chống trầy xám
Kích thước: 2m4 x 1m6 x 42cm (D x R x C)
Giá: 10.000k
Sản phẩm bao gồm: 2 ghế ghép lại vs các gối đi kèm
Chất liệu: da công nghiệp"""

    assert DESCRIPTION_MIGRATION.strip_price_lines(description) == """Ghế sofa góc 2m4 x 1m6 GHQ22 Broy da chống trầy xám
Kích thước: 2m4 x 1m6 x 42cm (D x R x C)
Sản phẩm bao gồm: 2 ghế ghép lại vs các gối đi kèm
Chất liệu: da công nghiệp"""
