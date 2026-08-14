"""Remove outdated price lines from product descriptions.

Revision ID: 005_remove_description_prices
Revises: 004_majority_discounted
"""

import re
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "005_remove_description_prices"
down_revision: Union[str, None] = "004_majority_discounted"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

PRICE_HEADER = re.compile(r"(?:kích thước\s+(?:vs|và)\s+)?giá\s*:?\s*$", re.IGNORECASE)
PRICE_AMOUNT = re.compile(
    r"\d[\d.,]*\s*(?:k(?!\w)|₫|vnd\b|vnđ\b|đồng\b|triệu\b)",
    re.IGNORECASE,
)
PRICE_WORD = re.compile(r"\bgiá\b", re.IGNORECASE)
OPTION_LINE = re.compile(r"^\s*[+-]")
DANGLING_SIZE_HEADER = re.compile(r"kích thước\s+(?:vs|và)\s*$", re.IGNORECASE)


def strip_price_lines(description: str) -> str | None:
    kept: list[str] = []
    in_price_block = False

    for line in description.splitlines():
        if PRICE_HEADER.search(line):
            if kept and DANGLING_SIZE_HEADER.search(kept[-1]):
                kept.pop()
            in_price_block = True
            continue

        has_amount = bool(PRICE_AMOUNT.search(line))
        if has_amount and (PRICE_WORD.search(line) or OPTION_LINE.search(line) or in_price_block):
            continue

        in_price_block = False
        kept.append(line)

    cleaned = "\n".join(kept).strip()
    return cleaned or None


def upgrade() -> None:
    products = sa.table(
        "products",
        sa.column("id", sa.Integer()),
        sa.column("description", sa.Text()),
    )
    connection = op.get_bind()
    rows = connection.execute(
        sa.select(products.c.id, products.c.description).where(products.c.description.is_not(None))
    ).mappings()

    for row in rows:
        cleaned = strip_price_lines(row["description"])
        if cleaned != row["description"]:
            connection.execute(
                products.update().where(products.c.id == row["id"]).values(description=cleaned)
            )


def downgrade() -> None:
    # Removed free-text prices cannot be reconstructed reliably.
    pass
