from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.order_item import OrderItemResponse


AdminOrderStatus = Literal[
    "pending",
    "confirmed",
    "preparing",
    "ready",
    "completed",
    "cancelled",
]


class AdminOrderStatusUpdate(BaseModel):
    status: AdminOrderStatus


class AdminOrderCustomer(BaseModel):
    id: int
    full_name: str
    email: str
    phone: str | None

    model_config = ConfigDict(from_attributes=True)


class AdminOrderResponse(BaseModel):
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
    items: list[OrderItemResponse]
    customer: AdminOrderCustomer

    model_config = ConfigDict(from_attributes=True)
