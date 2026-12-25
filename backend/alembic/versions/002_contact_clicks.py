"""Add daily contact-button click totals.

Revision ID: 002_contact_clicks
Revises: 001_initial_schema
Create Date: 2026-12-25 10:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '002_contact_clicks'
down_revision: Union[str, None] = '001_initial_schema'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # furniture_app gets its rights from the default privileges in ops/postgres/init/10-app-roles.sh.
    op.create_table('contact_clicks',
    sa.Column('product_id', sa.Integer(), nullable=False),
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('channel', sa.String(length=10), nullable=False),
    sa.Column('language_code', sa.String(length=5), nullable=False),
    sa.Column('clicks', sa.Integer(), nullable=False),
    sa.CheckConstraint("channel IN ('whatsapp', 'telegram', 'zalo')", name='ck_contact_clicks_channel'),
    sa.CheckConstraint("language_code IN ('vi', 'en', 'km')", name='ck_contact_clicks_language'),
    sa.CheckConstraint('clicks > 0', name='ck_contact_clicks_positive'),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('product_id', 'day', 'channel', 'language_code')
    )


def downgrade() -> None:
    op.drop_table('contact_clicks')
