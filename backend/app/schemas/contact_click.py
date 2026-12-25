from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.product import LanguageCode, RowId


class ContactClickCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    product_id: RowId
    channel: Literal["whatsapp", "telegram", "zalo"]
    language: LanguageCode


class ContactClickRow(BaseModel):
    product_id: int
    name: str
    sku: str | None
    is_hidden: bool
    whatsapp: int
    telegram: int
    zalo: int
    total: int


class ContactClickReport(BaseModel):
    first_day: date
    last_day: date
    items: list[ContactClickRow]
