"""Add English product content.

Revision ID: 007_product_english_content
Revises: 006_prices_to_usd
"""

import re
from typing import Any, Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "007_product_english_content"
down_revision: Union[str, None] = "006_prices_to_usd"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _translate_warranty(value: Any) -> str:
    text = str(value)
    text = re.sub(r"(\d+)\s*năm", r"\1 years", text, flags=re.IGNORECASE)
    text = re.sub(r"12\s*tháng", "12 months", text, flags=re.IGNORECASE)
    text = re.sub(r"tất cả chi tiết", "all components", text, flags=re.IGNORECASE)
    text = re.sub(r"tận nơi|tận nhà", "on-site", text, flags=re.IGNORECASE)
    return text


def upgrade() -> None:
    op.add_column("products", sa.Column("name_en", sa.String(length=255), nullable=True))
    op.add_column("products", sa.Column("description_en", sa.Text(), nullable=True))
    op.add_column("products", sa.Column("dimensions_en", sa.String(length=100), nullable=True))
    op.add_column("products", sa.Column("material_en", sa.Text(), nullable=True))
    op.add_column("products", sa.Column("color_en", sa.String(length=50), nullable=True))
    op.add_column("products", sa.Column("specs_en", postgresql.JSONB(), nullable=True))

    products = sa.table(
        "products",
        sa.column("id", sa.Integer()),
        sa.column("specs", postgresql.JSONB()),
        sa.column("specs_en", postgresql.JSONB()),
    )
    connection = op.get_bind()
    rows = connection.execute(sa.select(products.c.id, products.c.specs)).mappings()
    for row in rows:
        specs = row["specs"]
        if isinstance(specs, dict) and specs.get("Bảo hành"):
            connection.execute(
                products.update()
                .where(products.c.id == row["id"])
                .values(specs_en={"Bảo hành": _translate_warranty(specs["Bảo hành"])})
            )


def downgrade() -> None:
    op.drop_column("products", "specs_en")
    op.drop_column("products", "color_en")
    op.drop_column("products", "material_en")
    op.drop_column("products", "dimensions_en")
    op.drop_column("products", "description_en")
    op.drop_column("products", "name_en")
