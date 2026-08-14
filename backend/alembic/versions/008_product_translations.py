"""Normalize localized product content.

Revision ID: 008_product_translations
Revises: 007_product_english_content
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "008_product_translations"
down_revision: Union[str, None] = "007_product_english_content"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "product_translations",
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("language_code", sa.String(length=5), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("short_description", sa.Text(), nullable=True),
        sa.Column("material", sa.Text(), nullable=True),
        sa.Column("color", sa.String(length=100), nullable=True),
        sa.Column("dimensions_text", sa.String(length=255), nullable=True),
        sa.Column("slug", sa.String(length=255), nullable=True),
        sa.Column("seo_title", sa.String(length=255), nullable=True),
        sa.Column("seo_description", sa.Text(), nullable=True),
        sa.Column("specs", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("language_code IN ('vi', 'en', 'km')", name="ck_product_translations_language"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("product_id", "language_code"),
        sa.UniqueConstraint("language_code", "slug", name="uq_product_translations_language_slug"),
    )

    op.execute(
        """
        INSERT INTO product_translations (
            product_id, language_code, name, description, material, color,
            dimensions_text, slug, specs
        )
        SELECT id, 'vi', name, description, material, color, dimensions, slug, NULL
        FROM products
        """
    )
    op.execute(
        """
        INSERT INTO product_translations (
            product_id, language_code, name, description, material, color,
            dimensions_text, slug, specs
        )
        SELECT id, 'en', name_en, description_en, material_en, color_en,
               dimensions_en, NULL, specs_en
        FROM products
        WHERE NULLIF(BTRIM(name_en), '') IS NOT NULL
           OR description_en IS NOT NULL
           OR material_en IS NOT NULL
           OR color_en IS NOT NULL
           OR dimensions_en IS NOT NULL
           OR specs_en IS NOT NULL
        """
    )


def downgrade() -> None:
    op.drop_table("product_translations")
