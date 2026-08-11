"""Bridge the material text revision already present in deployed databases.

Revision ID: 002_material_as_text
Revises: 001_initial_products
"""

from typing import Sequence, Union


revision: str = "002_material_as_text"
down_revision: Union[str, None] = "001_initial_products"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # The initial migration already defines material as Text.
    pass


def downgrade() -> None:
    pass
