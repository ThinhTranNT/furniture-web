from decimal import Decimal

from app.seed import seed_prices


def test_seed_catalog_matches_discount_target():
    prices = [seed_prices(Decimal("1000000"), number) for number in range(1, 11)]

    assert sum(original_price is not None for _, original_price in prices) == 7
    assert all(price < original_price for price, original_price in prices if original_price is not None)
    assert all(price % 10 == 9 for pair in prices for price in pair if price is not None)
