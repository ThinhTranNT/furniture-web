from datetime import datetime
from pydantic import BaseModel, ConfigDict

class RoomBase(BaseModel):
    name: str
    slug: str
    icon: str | None = None
    description: str | None = None
    display_order: int = 0

class RoomResponse(RoomBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
