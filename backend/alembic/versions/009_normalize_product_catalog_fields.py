"""Normalize catalog fields and relationship constraints.

Revision ID: 009_normalize_catalog_fields
Revises: 008_product_translations
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "009_normalize_catalog_fields"
down_revision: Union[str, None] = "008_product_translations"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("products", sa.Column("sku", sa.String(length=100), nullable=True))
    op.add_column(
        "products",
        sa.Column("price_on_request", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.create_unique_constraint("uq_products_sku", "products", ["sku"])

    op.execute(
        """
        UPDATE products
        SET sku = NULLIF(BTRIM(specs->>'sku'), ''),
            price_on_request = COALESCE((specs->>'price_on_request')::boolean, false),
            specs = specs - 'sku' - 'price_on_request'
        """
    )

    op.create_index("ix_product_rooms_room_id", "product_rooms", ["room_id"])
    op.create_index(
        "uq_product_images_primary",
        "product_images",
        ["product_id"],
        unique=True,
        postgresql_where=sa.text("is_primary"),
    )

    # Primary keys already provide these indexes.
    op.drop_index("ix_products_id", table_name="products")
    op.drop_index("ix_categories_id", table_name="categories")
    op.drop_index("ix_rooms_id", table_name="rooms")
    op.drop_index("ix_product_images_id", table_name="product_images")


def downgrade() -> None:
    op.create_index("ix_product_images_id", "product_images", ["id"])
    op.create_index("ix_rooms_id", "rooms", ["id"])
    op.create_index("ix_categories_id", "categories", ["id"])
    op.create_index("ix_products_id", "products", ["id"])

    op.drop_index("uq_product_images_primary", table_name="product_images")
    op.drop_index("ix_product_rooms_room_id", table_name="product_rooms")

    op.execute(
        """
        UPDATE products
        SET specs = COALESCE(specs, '{}'::jsonb)
            || jsonb_build_object('sku', sku, 'price_on_request', price_on_request)
        """
    )
    op.drop_constraint("uq_products_sku", "products", type_="unique")
    op.drop_column("products", "price_on_request")
    op.drop_column("products", "sku")
