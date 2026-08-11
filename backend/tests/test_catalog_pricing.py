import importlib.util
from decimal import Decimal
from pathlib import Path

from app.seed import seed_prices


MIGRATION_PATH = Path(__file__).parents[1] / "alembic" / "versions" / "003_catalog_pricing_and_new_status.py"
SPEC = importlib.util.spec_from_file_location("catalog_pricing_migration", MIGRATION_PATH)
MIGRATION = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(MIGRATION)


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
