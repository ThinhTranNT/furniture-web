from datetime import date

from sqlalchemy import CheckConstraint, Date, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ContactClick(Base):
    """Daily total of contact-button clicks. Holds nothing about who clicked."""

    __tablename__ = "contact_clicks"
    __table_args__ = (
        CheckConstraint("channel IN ('whatsapp', 'telegram', 'zalo')", name="ck_contact_clicks_channel"),
        CheckConstraint("language_code IN ('vi', 'en', 'km')", name="ck_contact_clicks_language"),
        CheckConstraint("clicks > 0", name="ck_contact_clicks_positive"),
    )

    # Only erasing a product deletes its counts; moving it to the trash keeps them.
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        primary_key=True,
    )
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    channel: Mapped[str] = mapped_column(String(10), primary_key=True)
    language_code: Mapped[str] = mapped_column(String(5), primary_key=True)
    clicks: Mapped[int] = mapped_column(Integer, nullable=False)
