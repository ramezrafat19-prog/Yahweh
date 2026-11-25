from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, SecretStr


class PaymentCreate(BaseModel):
    order_id: int = Field(gt=0)
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    method: str = Field(min_length=1, max_length=30)
    status: str = Field(default="pending", min_length=1, max_length=30)
    transaction_id: SecretStr | None = Field(default=None, max_length=255)
    paid_at: datetime | None = None


class PaymentUpdate(BaseModel):
    order_id: int | None = Field(default=None, gt=0)
    amount: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    method: str | None = Field(default=None, min_length=1, max_length=30)
    status: str | None = Field(default=None, min_length=1, max_length=30)
    transaction_id: SecretStr | None = Field(default=None, max_length=255)
    paid_at: datetime | None = None


class PaymentResponse(BaseModel):
    id: int
    order_id: int
    amount: Decimal
    method: str
    status: str
    paid_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
