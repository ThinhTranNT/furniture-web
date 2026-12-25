from typing import Annotated, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.product import RowId, reject_nul

MAX_SELECTED = 5000
BulkAction = Literal["hide", "show", "trash", "category", "discount", "undo_discount", "restore", "erase"]


class BulkFilter(BaseModel):
    """The filter of the admin list, for "select everything that matches"."""

    model_config = ConfigDict(extra="forbid")

    category: Optional[str] = Field(default=None, max_length=100)
    room: Optional[str] = Field(default=None, max_length=100)
    search: Optional[str] = Field(default=None, max_length=100)
    status: Optional[Literal["visible", "hidden"]] = None

    _no_nul = model_validator(mode="before")(reject_nul)


class BulkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: BulkAction
    ids: Optional[list[RowId]] = Field(default=None, min_length=1, max_length=MAX_SELECTED)
    filter: Optional[BulkFilter] = None
    # For "category"; null takes the products out of their category.
    category_id: Optional[RowId] = None
    # For "discount".
    percent: Optional[Annotated[int, Field(strict=True, ge=1, le=99)]] = None

    @model_validator(mode="after")
    def one_clear_request(self):
        if (self.ids is None) == (self.filter is None):
            raise ValueError("Give either ids or filter")
        if (self.action == "discount") != (self.percent is not None):
            raise ValueError("percent is required for a discount and only for a discount")
        if (self.action == "category") != ("category_id" in self.model_fields_set):
            raise ValueError("category_id is required for a category change and only for that")
        return self


class BulkApply(BulkRequest):
    fingerprint: str = Field(pattern="^[0-9a-f]{64}$")
