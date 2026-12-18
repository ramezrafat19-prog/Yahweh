from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.order_item import OrderItemResponse


class OrderItemInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    menu_item_id: int = Field(gt=0)
    quantity: int = Field(gt=0)


class OrderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    address_id: int | None = Field(default=None, gt=0)
    notes: str | None = None
    items: list[OrderItemInput] = Field(min_length=1)

    @field_validator("items")
    @classmethod
    def validate_unique_menu_items(
        cls,
        items: list[OrderItemInput],
    ) -> list[OrderItemInput]:
        menu_item_ids = [item.menu_item_id for item in items]
        if len(menu_item_ids) != len(set(menu_item_ids)):
            raise ValueError("Each menu item may only appear once")
        return items


class OrderUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    address_id: int | None = Field(default=None, gt=0)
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
    items: list[OrderItemResponse]

    model_config = ConfigDict(from_attributes=True)
