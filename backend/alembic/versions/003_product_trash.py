"""Add hiding and the trash to products.

Upgrade: every existing product stays visible and out of the trash.

Downgrade: the older website knows neither hidden nor trashed products and would show them all to
visitors, so by default the downgrade REFUSES to run while there are any. Either restore, erase or
show them in the admin first, or state what should happen:

    alembic -x trashed=erase downgrade 002_contact_clicks   # erases trashed products for good
    alembic -x hidden=show downgrade 002_contact_clicks     # hidden products become visible

Both options can be given together. Take a backup first.

Revision ID: 003_product_trash
Revises: 002_contact_clicks
Create Date: 2026-12-25 15:00:00

"""
from typing import Sequence, Union

from alembic import context, op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '003_product_trash'
down_revision: Union[str, None] = '002_contact_clicks'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('products', sa.Column('is_hidden', sa.Boolean(), server_default=sa.false(), nullable=False))
    op.add_column('products', sa.Column('trashed_at', sa.DateTime(timezone=True), nullable=True))
    op.create_index(op.f('ix_products_trashed_at'), 'products', ['trashed_at'], unique=False)


def downgrade() -> None:
    if context.is_offline_mode():
        raise RuntimeError("This downgrade must check for hidden and trashed products, so it cannot be written as SQL (--sql).")
    options = context.get_x_argument(as_dictionary=True)
    connection = op.get_bind()
    connection.execute(sa.text("LOCK TABLE products IN ACCESS EXCLUSIVE MODE"))
    if options.get('trashed') == 'erase':
        # Translations, images, rooms and contact clicks go with them (ON DELETE CASCADE).
        connection.execute(sa.text("DELETE FROM products WHERE trashed_at IS NOT NULL"))
    trashed = connection.scalar(sa.text("SELECT count(*) FROM products WHERE trashed_at IS NOT NULL"))
    hidden = connection.scalar(sa.text("SELECT count(*) FROM products WHERE is_hidden AND trashed_at IS NULL"))
    if trashed or (hidden and options.get('hidden') != 'show'):
        raise RuntimeError(
            f"Downgrade stopped, nothing was changed: {trashed} trashed and {hidden} hidden products would "
            "become visible to visitors. Restore, erase or show them in the admin first, or run again with "
            "-x trashed=erase (erases trashed products for good) and/or -x hidden=show."
        )
    op.drop_index(op.f('ix_products_trashed_at'), table_name='products')
    op.drop_column('products', 'trashed_at')
    op.drop_column('products', 'is_hidden')
