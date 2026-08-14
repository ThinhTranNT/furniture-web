"""Move Vietnamese warranty into product translations.

Revision ID: 011_move_warranty_translation
Revises: 010_expand_legacy_fields
"""

from typing import Sequence, Union

from alembic import op


revision: str = "011_move_warranty_translation"
down_revision: Union[str, None] = "010_expand_legacy_fields"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE product_translations AS translation
        SET specs = jsonb_build_object('Bảo hành', product.specs->'Bảo hành')
                    || COALESCE(translation.specs, '{}'::jsonb)
        FROM products AS product
        WHERE translation.product_id = product.id
          AND translation.language_code = 'vi'
          AND product.specs ? 'Bảo hành'
        """
    )
    op.execute("UPDATE products SET specs = specs - 'Bảo hành' WHERE specs ? 'Bảo hành'")


def downgrade() -> None:
    op.execute(
        """
        UPDATE products AS product
        SET specs = COALESCE(product.specs, '{}'::jsonb)
                    || jsonb_build_object('Bảo hành', translation.specs->'Bảo hành')
        FROM product_translations AS translation
        WHERE translation.product_id = product.id
          AND translation.language_code = 'vi'
          AND translation.specs ? 'Bảo hành'
        """
    )
    op.execute(
        """
        UPDATE product_translations
        SET specs = NULLIF(specs - 'Bảo hành', '{}'::jsonb)
        WHERE language_code = 'vi' AND specs ? 'Bảo hành'
        """
    )
