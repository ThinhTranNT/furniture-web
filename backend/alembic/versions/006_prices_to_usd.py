"""Convert product prices from VND to rounded USD prices.

Revision ID: 006_prices_to_usd
Revises: 005_remove_description_prices
"""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any, Callable, Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "006_prices_to_usd"
down_revision: Union[str, None] = "005_remove_description_prices"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

VND_PER_USD = Decimal("26000")
TEN = Decimal("10")


def _to_usd(vnd: Decimal) -> Decimal:
    if vnd <= 0:
        return Decimal("0")
    rounded = (vnd / VND_PER_USD / TEN).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * TEN
    return max(TEN, rounded) - Decimal("1")


def _to_vnd(usd: Decimal) -> Decimal:
    if usd <= 0:
        return Decimal("0")
    return (usd + Decimal("1")) * VND_PER_USD


def _convert_specs(specs: Any, converter: Callable[[Decimal], Decimal]) -> Any:
    if not isinstance(specs, dict) or not isinstance(specs.get("variants"), list):
        return specs

    updated = dict(specs)
    variants = []
    for raw_variant in specs["variants"]:
        variant = dict(raw_variant) if isinstance(raw_variant, dict) else raw_variant
        if isinstance(variant, dict):
            for field in ("price", "original_price"):
                if variant.get(field) is None:
                    continue
                try:
                    variant[field] = int(converter(Decimal(str(variant[field]))))
                except (InvalidOperation, TypeError, ValueError):
                    pass
        variants.append(variant)
    updated["variants"] = variants
    return updated


def _convert_products(converter: Callable[[Decimal], Decimal]) -> None:
    products = sa.table(
        "products",
        sa.column("id", sa.Integer()),
        sa.column("price", sa.Numeric(15, 0)),
        sa.column("original_price", sa.Numeric(15, 0)),
        sa.column("specs", postgresql.JSONB()),
    )
    connection = op.get_bind()
    rows = connection.execute(
        sa.select(products.c.id, products.c.price, products.c.original_price, products.c.specs)
    ).mappings()

    for row in rows:
        connection.execute(
            products.update()
            .where(products.c.id == row["id"])
            .values(
                price=converter(Decimal(row["price"])),
                original_price=(
                    converter(Decimal(row["original_price"]))
                    if row["original_price"] is not None
                    else None
                ),
                specs=_convert_specs(row["specs"], converter),
            )
        )


def upgrade() -> None:
    _convert_products(_to_usd)


def downgrade() -> None:
    _convert_products(_to_vnd)
