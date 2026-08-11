"""Create catalog pricing and add the new-product status.

Revision ID: 003_catalog_pricing
Revises: 002_material_as_text
"""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any, Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "003_catalog_pricing"
down_revision: Union[str, None] = "002_material_as_text"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

HUNDRED_THOUSAND = Decimal("100000")


def _discount_rate(product_id: int, catalog_price: Decimal) -> int:
    if catalog_price < Decimal("15000000"):
        return 20 + product_id % 11  # 20-30%
    if catalog_price < Decimal("40000000"):
        return 15 + product_id % 11  # 15-25%
    return 10 + product_id % 9  # 10-18%


def _rounded_sale_price(catalog_price: Decimal, rate: int) -> Decimal:
    discounted = catalog_price * Decimal(100 - rate) / Decimal(100)
    return (discounted / HUNDRED_THOUSAND).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * HUNDRED_THOUSAND


def _migrate_specs(specs: Any, multiplier: Decimal, discounted: bool, rate: int) -> Any:
    if not isinstance(specs, dict) or not isinstance(specs.get("variants"), list):
        return specs

    updated = dict(specs)
    variants = []
    for raw_variant in specs["variants"]:
        variant = dict(raw_variant) if isinstance(raw_variant, dict) else raw_variant
        if isinstance(variant, dict) and "price" in variant:
            try:
                catalog = Decimal(str(variant["price"])) * multiplier
                variant["price"] = int(_rounded_sale_price(catalog, rate) if discounted else catalog)
                if discounted:
                    variant["original_price"] = int(catalog)
                else:
                    variant.pop("original_price", None)
            except (InvalidOperation, TypeError, ValueError):
                pass
        variants.append(variant)
    updated["variants"] = variants
    return updated


def _restore_specs(specs: Any) -> Any:
    if not isinstance(specs, dict) or not isinstance(specs.get("variants"), list):
        return specs

    updated = dict(specs)
    variants = []
    for raw_variant in specs["variants"]:
        variant = dict(raw_variant) if isinstance(raw_variant, dict) else raw_variant
        if isinstance(variant, dict) and "price" in variant:
            try:
                catalog = Decimal(str(variant.get("original_price", variant["price"])))
                variant["price"] = int((catalog / Decimal(3)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
                variant.pop("original_price", None)
            except (InvalidOperation, TypeError, ValueError):
                pass
        variants.append(variant)
    updated["variants"] = variants
    return updated


def upgrade() -> None:
    op.add_column(
        "products",
        sa.Column("is_new", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.create_index(op.f("ix_products_is_new"), "products", ["is_new"], unique=False)

    products = sa.table(
        "products",
        sa.column("id", sa.Integer()),
        sa.column("price", sa.Numeric(15, 0)),
        sa.column("original_price", sa.Numeric(15, 0)),
        sa.column("specs", postgresql.JSONB()),
        sa.column("is_new", sa.Boolean()),
    )
    connection = op.get_bind()
    rows = connection.execute(sa.select(products.c.id, products.c.price, products.c.specs)).mappings().all()

    new_count = max(1, (len(rows) + 19) // 20) if rows else 0
    new_ids = {
        row.id
        for row in connection.execute(
            sa.text("SELECT id FROM products ORDER BY created_at DESC, id DESC LIMIT :limit"),
            {"limit": new_count},
        )
    }

    for row in rows:
        current_price = Decimal(row["price"])
        catalog_price = current_price * Decimal(3)
        discounted = current_price > 0 and row["id"] % 3 == 0
        rate = _discount_rate(row["id"], catalog_price) if discounted else 0
        sale_price = _rounded_sale_price(catalog_price, rate) if discounted else catalog_price

        connection.execute(
            products.update()
            .where(products.c.id == row["id"])
            .values(
                price=sale_price,
                original_price=catalog_price if discounted else None,
                specs=_migrate_specs(row["specs"], Decimal(3), discounted, rate),
                is_new=row["id"] in new_ids,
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
        sa.select(products.c.id, products.c.price, products.c.original_price, products.c.specs)
    ).mappings().all()

    for row in rows:
        catalog_price = Decimal(row["original_price"] or row["price"])
        connection.execute(
            products.update()
            .where(products.c.id == row["id"])
            .values(
                price=(catalog_price / Decimal(3)).quantize(Decimal("1"), rounding=ROUND_HALF_UP),
                original_price=None,
                specs=_restore_specs(row["specs"]),
            )
        )

    op.drop_index(op.f("ix_products_is_new"), table_name="products")
    op.drop_column("products", "is_new")
