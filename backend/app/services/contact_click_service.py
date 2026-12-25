import time
from collections import Counter
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import case, func, select
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.contact_click import ContactClick
from app.models.product import Product
from app.models.product_scope import CURRENT
from app.schemas.contact_click import ContactClickCreate, ContactClickReport, ContactClickRow

# Asia/Phnom_Penh. A fixed offset needs no time zone database (Windows and slim images may lack one),
# and Cambodia has no daylight saving time.
CAMBODIA = timezone(timedelta(hours=7), "Asia/Phnom_Penh")

# Highest daily total for one product, channel and language. Far above what the shop gets in chats.
DAILY_LIMIT = 300


def cambodia_day(now: datetime | None = None) -> date:
    return (now or datetime.now(timezone.utc)).astimezone(CAMBODIA).date()


class ClickLimiter:
    """Caps clicks per minute by product and for the whole site, without looking at who sends them.

    Kept in the memory of one server process; DAILY_LIMIT in the database holds across processes and restarts.
    """

    def __init__(self, per_product: int = 20, per_site: int = 120):
        self.per_product = per_product
        self.per_site = per_site
        self.reset()

    def reset(self):
        self._minute = None
        self._site = 0
        self._products: Counter[int] = Counter()

    def allow(self, product_id: int) -> bool:
        minute = int(time.monotonic() // 60)
        if minute != self._minute:
            self.reset()
            self._minute = minute
        if self._site >= self.per_site or self._products[product_id] >= self.per_product:
            return False
        self._site += 1
        self._products[product_id] += 1
        return True


click_limiter = ClickLimiter()


class ContactClickService:
    @staticmethod
    async def product_exists(db: AsyncSession, product_id: int) -> bool:
        """Whether visitors can see the product; hidden and trashed ones count no clicks."""
        return await db.scalar(select(Product.id).where(Product.id == product_id)) is not None

    @staticmethod
    async def add(db: AsyncSession, click: ContactClickCreate) -> bool:
        """Add one to today's total in a single statement, so simultaneous clicks are all counted.

        Returns False when the daily limit is reached.
        """
        insert = sqlite.insert if db.get_bind().dialect.name == "sqlite" else postgresql.insert
        result = await db.execute(
            insert(ContactClick)
            .values(
                product_id=click.product_id,
                day=cambodia_day(),
                channel=click.channel,
                language_code=click.language,
                clicks=1,
            )
            .on_conflict_do_update(
                index_elements=["product_id", "day", "channel", "language_code"],
                set_={"clicks": ContactClick.clicks + 1},
                where=ContactClick.clicks < DAILY_LIMIT,
            )
        )
        await db.commit()
        return result.rowcount > 0

    @staticmethod
    async def report(db: AsyncSession, days: int) -> ContactClickReport:
        """Products ranked by clicks over the last `days` Cambodia days, today included."""
        last_day = cambodia_day()
        first_day = last_day - timedelta(days=days - 1)
        total = func.sum(ContactClick.clicks)

        def channel_total(channel: str):
            return func.sum(case((ContactClick.channel == channel, ContactClick.clicks), else_=0)).label(channel)

        rows = await db.execute(
            select(
                Product.id.label("product_id"),
                Product.name,
                Product.sku,
                Product.is_hidden,
                channel_total("whatsapp"),
                channel_total("telegram"),
                channel_total("zalo"),
                total.label("total"),
            )
            .join(ContactClick, ContactClick.product_id == Product.id)
            .where(ContactClick.day.between(first_day, last_day))
            .group_by(Product.id, Product.name, Product.sku, Product.is_hidden)
            .order_by(total.desc(), Product.id)
            .execution_options(**CURRENT)
        )
        return ContactClickReport(
            first_day=first_day,
            last_day=last_day,
            items=[ContactClickRow(**row) for row in rows.mappings()],
        )
