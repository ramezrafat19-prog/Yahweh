from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class OrderCreate(BaseModel):
    user_id: int = Field(gt=0)
    address_id: int | None = Field(default=None, gt=0)
    status: str = Field(default="pending", min_length=1, max_length=30)
    subtotal: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    delivery_fee: Decimal = Field(default=Decimal("0"), ge=0, max_digits=10, decimal_places=2)
    total: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    notes: str | None = None


class OrderUpdate(BaseModel):
    user_id: int | None = Field(default=None, gt=0)
    address_id: int | None = Field(default=None, gt=0)
    status: str | None = Field(default=None, min_length=1, max_length=30)
    subtotal: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    delivery_fee: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    total: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    notes: str | None = None


class OrderResponse(BaseModel):
    id: int
    user_id: int
    address_id: int | None
    status: str
    subtotal: Decimal
    delivery_fee: Decimal
    total: Decimal
    notes: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
