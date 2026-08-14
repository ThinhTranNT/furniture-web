"""Remove the completed translation review gate.

Revision ID: 015_remove_translation_review
Revises: 014_translation_review_status
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "015_remove_translation_review"
down_revision: Union[str, None] = "014_translation_review_status"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column("product_translations", "is_reviewed")


def downgrade() -> None:
    op.add_column(
        "product_translations",
        sa.Column("is_reviewed", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
