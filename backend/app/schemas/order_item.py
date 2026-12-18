from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class OrderItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: int = Field(gt=0)
    menu_item_id: int = Field(gt=0)
    quantity: int = Field(gt=0)


class OrderItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: int | None = Field(default=None, gt=0)
    menu_item_id: int | None = Field(default=None, gt=0)
    quantity: int | None = Field(default=None, gt=0)


class OrderItemResponse(BaseModel):
    id: int
    order_id: int
    menu_item_id: int
    quantity: int
    unit_price: Decimal

    model_config = ConfigDict(from_attributes=True)
