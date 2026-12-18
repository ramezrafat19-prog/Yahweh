
from datetime import datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    field_validator
)


class MenuItemCreate(BaseModel):
    category_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=150)
    description: str | None = None
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    image_url: HttpUrl | None = None
    is_available: bool = True
    preparation_time: int | None = Field(default=None, gt=0)

    ingredient_ids: list[int] = []
    allergen_ids: list[int] = []

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Menu item name cannot be empty")
        return value


class MenuItemUpdate(BaseModel):
    category_id: int | None = Field(default=None, gt=0)
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    price: Decimal | None = Field(
        default=None, gt=0, max_digits=10, decimal_places=2
    )
    image_url: HttpUrl | None = None
    is_available: bool | None = None
    preparation_time: int | None = Field(default=None, gt=0)

    ingredient_ids: list[int] | None = None
    allergen_ids: list[int] | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Menu item name cannot be empty")
        return value


class MenuItemResponse(BaseModel):
    id: int
    slug: str | None
    category_id: int
    name: str
    description: str | None
    price: Decimal
    image_url: str | None
    is_available: bool
    preparation_time: int | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
