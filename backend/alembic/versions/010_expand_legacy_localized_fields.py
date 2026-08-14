"""Expand legacy localized fields to match translation validation.

Revision ID: 010_expand_legacy_fields
Revises: 009_normalize_catalog_fields
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "010_expand_legacy_fields"
down_revision: Union[str, None] = "009_normalize_catalog_fields"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    for column in ("dimensions", "dimensions_en"):
        op.alter_column("products", column, type_=sa.String(length=255), existing_nullable=True)
    for column in ("color", "color_en"):
        op.alter_column("products", column, type_=sa.String(length=100), existing_nullable=True)


def downgrade() -> None:
    for column in ("color", "color_en"):
        op.alter_column(
            "products",
            column,
            type_=sa.String(length=50),
            existing_nullable=True,
            postgresql_using=f"LEFT({column}, 50)",
        )
    for column in ("dimensions", "dimensions_en"):
        op.alter_column(
            "products",
            column,
            type_=sa.String(length=100),
            existing_nullable=True,
            postgresql_using=f"LEFT({column}, 100)",
        )
