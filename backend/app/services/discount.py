"""Percent discounts on a product's main price and on its variant prices.

Rounding rule: a discounted price is rounded to the nearest whole dollar, and exactly half a
dollar rounds up. The discount is always taken from the price before any discount, so applying
one twice, or applying a different one later, never stacks.
"""
from copy import deepcopy
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

SKIP_ON_REQUEST = "on_request"
SKIP_ZERO = "zero"
SKIP_UNREADABLE = "unreadable"


@dataclass
class PriceLine:
    variant: str | None  # variant code; None is the main price
    old: int | float
    new: int | float
    original: int | float | None


@dataclass
class PriceChange:
    values: dict = field(default_factory=dict)  # new column values; empty when nothing changes
    lines: list[PriceLine] = field(default_factory=list)
    skipped: str = ""


class _Skip(Exception):
    pass


def _number(value) -> Decimal | None:
    """A stored price; None when there is none. Variant prices may be stored as text."""
    if value is None or value == "":
        return None
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        raise _Skip(SKIP_UNREADABLE) from None
    if not number.is_finite() or number < 0:
        raise _Skip(SKIP_UNREADABLE)
    return number


def _plain(value: Decimal | None):
    if value is None:
        return None
    return int(value) if value == value.to_integral_value() else float(value)


def discounted(base: Decimal, percent: int) -> Decimal:
    return (base * (100 - percent) / 100).quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _reprice(price: Decimal | None, original: Decimal | None, percent: int | None):
    """The new (price, original price). `percent` None takes the discount away."""
    if percent is None:
        return (original, None) if original else (price, original)
    if not price:
        return price, original
    base = original or price
    new = discounted(base, percent)
    if new == 0:
        raise _Skip(SKIP_ZERO)
    # On a very low price the discount can round away entirely; then there is none to show.
    return new, base if new < base else None


def price_change(product, percent: int | None) -> PriceChange:
    """What a discount, or its removal, does to one product. Changes nothing itself."""
    if percent is not None and (product.price_on_request or not product.price):
        return PriceChange(skipped=SKIP_ON_REQUEST)
    result = PriceChange()
    try:
        price, original = Decimal(product.price), _number(product.original_price)
        new, new_original = _reprice(price, original, percent)
        if (new, new_original) != (price, original):
            result.values.update(price=new, original_price=new_original)
            result.lines.append(PriceLine(None, _plain(price), _plain(new), _plain(new_original)))

        specs = deepcopy(product.specs)
        variants = specs.get("variants") if isinstance(specs, dict) else None
        changed = False
        for position, variant in enumerate(variants if isinstance(variants, list) else [], start=1):
            if not isinstance(variant, dict):
                continue
            price, original = _number(variant.get("price")), _number(variant.get("original_price"))
            new, new_original = _reprice(price, original, percent)
            if (new, new_original) == (price, original):
                continue
            changed = True
            variant["price"] = _plain(new)
            variant["original_price"] = _plain(new_original)
            result.lines.append(PriceLine(
                str(variant.get("code") or f"v{position}"), _plain(price), _plain(new), _plain(new_original),
            ))
        if changed:
            result.values["specs"] = specs
    except _Skip as skip:
        return PriceChange(skipped=str(skip))
    return result
