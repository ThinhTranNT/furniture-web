"""Gate machine translations behind review status.

Revision ID: 014_translation_review_status
Revises: 013_translation_cleanup
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "014_translation_review_status"
down_revision: Union[str, None] = "013_translation_cleanup"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "product_translations",
        sa.Column("is_reviewed", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.execute("UPDATE product_translations SET is_reviewed = true WHERE language_code = 'vi'")


def downgrade() -> None:
    op.drop_column("product_translations", "is_reviewed")
