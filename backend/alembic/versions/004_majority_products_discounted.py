"""Increase discounted products to about 70% of the catalog.

Revision ID: 004_majority_discounted
Revises: 003_catalog_pricing
"""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any, Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "004_majority_discounted"
down_revision: Union[str, None] = "003_catalog_pricing"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

HUNDRED_THOUSAND = Decimal("100000")


def _discount_rate(product_id: int, price: Decimal) -> int:
    if price < Decimal("15000000"):
        return 20 + product_id % 11
    if price < Decimal("40000000"):
        return 15 + product_id % 11
    return 10 + product_id % 9


def _sale_price(price: Decimal, rate: int) -> Decimal:
    discounted = price * Decimal(100 - rate) / Decimal(100)
    return (discounted / HUNDRED_THOUSAND).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * HUNDRED_THOUSAND


def _discount_variants(specs: Any, rate: int) -> Any:
    if not isinstance(specs, dict) or not isinstance(specs.get("variants"), list):
        return specs
    updated = dict(specs)
    variants = []
    for raw_variant in specs["variants"]:
        variant = dict(raw_variant) if isinstance(raw_variant, dict) else raw_variant
        if isinstance(variant, dict) and "price" in variant:
            try:
                original = Decimal(str(variant["price"]))
                variant["original_price"] = int(original)
                variant["price"] = int(_sale_price(original, rate))
            except (InvalidOperation, TypeError, ValueError):
                pass
        variants.append(variant)
    updated["variants"] = variants
    return updated


def _restore_variants(specs: Any) -> Any:
    if not isinstance(specs, dict) or not isinstance(specs.get("variants"), list):
        return specs
    updated = dict(specs)
    variants = []
    for raw_variant in specs["variants"]:
        variant = dict(raw_variant) if isinstance(raw_variant, dict) else raw_variant
        if isinstance(variant, dict) and variant.get("original_price") is not None:
            variant["price"] = variant.pop("original_price")
        variants.append(variant)
    updated["variants"] = variants
    return updated


def upgrade() -> None:
    products = sa.table(
        "products",
        sa.column("id", sa.Integer()),
        sa.column("price", sa.Numeric(15, 0)),
        sa.column("original_price", sa.Numeric(15, 0)),
        sa.column("specs", postgresql.JSONB()),
    )
    connection = op.get_bind()
    total = connection.scalar(sa.select(sa.func.count()).select_from(products)) or 0
    discounted = connection.scalar(
        sa.select(sa.func.count()).select_from(products).where(products.c.original_price > products.c.price)
    ) or 0
    target = (total * 7 + 9) // 10
    needed = max(0, target - discounted)

    candidates = connection.execute(
        sa.select(products.c.id, products.c.price, products.c.specs)
        .where(products.c.price > 0, products.c.original_price.is_(None))
        .order_by(products.c.id)
        .limit(needed)
    ).mappings().all()

    for row in candidates:
        original = Decimal(row["price"])
        rate = _discount_rate(row["id"], original)
        connection.execute(
            products.update()
            .where(products.c.id == row["id"])
            .values(
                price=_sale_price(original, rate),
                original_price=original,
                specs=_discount_variants(row["specs"], rate),
            )
        )


def downgrade() -> None:
    products = sa.table(
        "products",
        sa.column("id", sa.Integer()),
        sa.column("price", sa.Numeric(15, 0)),
        sa.column("original_price", sa.Numeric(15, 0)),
        sa.column("specs", postgresql.JSONB()),
    )
    connection = op.get_bind()
    rows = connection.execute(
        sa.select(products.c.id, products.c.original_price, products.c.specs)
        .where(products.c.original_price.is_not(None), products.c.id % 3 != 0)
    ).mappings().all()

    for row in rows:
        connection.execute(
            products.update()
            .where(products.c.id == row["id"])
            .values(
                price=row["original_price"],
                original_price=None,
                specs=_restore_variants(row["specs"]),
            )
        )
