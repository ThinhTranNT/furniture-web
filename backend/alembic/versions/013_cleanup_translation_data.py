"""Clean generated translation data and obsolete product spec keys.

Revision ID: 013_translation_cleanup
Revises: 012_translation_source

This is an irreversible data cleanup. Back up products and
product_translations before upgrading if the removed legacy values are needed.
"""

from typing import Sequence, Union

from alembic import op


revision: str = "013_translation_cleanup"
down_revision: Union[str, None] = "012_translation_source"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE product_translations AS km
        SET slug = COALESCE(NULLIF(BTRIM(en.slug), ''), 'product-' || km.product_id)
        FROM product_translations AS en
        WHERE km.product_id = en.product_id
          AND km.language_code = 'km'
          AND en.language_code = 'en'
        """
    )
    op.execute(
        "UPDATE product_translations SET specs = NULL WHERE specs = 'null'::jsonb"
    )
    op.execute(
        """
        UPDATE products
        SET specs = NULLIF(
            specs - 'child_category' - 'parent_category_en' - 'room_en',
            '{}'::jsonb
        )
        WHERE jsonb_typeof(specs) = 'object'
          AND specs ?| array['child_category', 'parent_category_en', 'room_en']
        """
    )


def downgrade() -> None:
    # Data-only cleanup: invalid Khmer slugs and obsolete denormalized keys are
    # intentionally not restored.
    pass
