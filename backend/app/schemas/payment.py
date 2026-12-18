from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PaymentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: int = Field(gt=0)
    method: str = Field(min_length=1, max_length=30)


class PaymentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    method: str | None = Field(default=None, min_length=1, max_length=30)


class PaymentResponse(BaseModel):
    id: int
    order_id: int
    amount: Decimal
    method: str
    status: str
    paid_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
