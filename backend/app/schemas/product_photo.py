from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.product import RowId

MAX_PRODUCT_PHOTOS = 50  # The same as ProductCreate.images.
MAX_BATCH_FILES = 500  # The same as frontend/lib/photo-files.mjs.

FileName = Annotated[str, Field(min_length=1, max_length=255)]
# Only addresses this server generated itself.
UploadedUrl = Annotated[str, Field(pattern=r"^/media/products/[0-9a-f]{32}\.(jpg|webp)$")]


class PhotoUploaded(BaseModel):
    url: str


class PhotoNames(BaseModel):
    names: list[FileName] = Field(min_length=1, max_length=MAX_BATCH_FILES)


class PhotoMatch(BaseModel):
    status: Literal["matched", "unmatched", "ambiguous", "in_trash"]
    sku: str | None
    order: int
    message: str
    product_id: int | None
    product_name: str
    image_count: int


class PhotoMatches(BaseModel):
    items: list[PhotoMatch]
    storage_problem: str


class PhotoAttach(BaseModel):
    product_id: RowId
    sku: str = Field(min_length=1, max_length=100)
    mode: Literal["add", "replace"]
    urls: list[UploadedUrl] = Field(min_length=1, max_length=MAX_PRODUCT_PHOTOS)

    @field_validator("urls")
    @classmethod
    def distinct(cls, value):
        if len(set(value)) != len(value):
            raise ValueError("must not repeat a photo")
        return value


class PhotoAttached(BaseModel):
    image_count: int
