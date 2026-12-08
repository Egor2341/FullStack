from pydantic import BaseModel
from datetime import datetime


class ExchangeDto(BaseModel):
    rates: dict[str, float]
    updated_at: datetime
    stale: bool = False
    message: str | None = None
