from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ReservationCreate(BaseModel):
    user_id: int = Field(gt=0)
    table_id: int = Field(gt=0)
    reservation_date: datetime
    guests_count: int = Field(gt=0)
    status: str = Field(default="pending", min_length=1, max_length=30)
    notes: str | None = None


class ReservationUpdate(BaseModel):
    user_id: int | None = Field(default=None, gt=0)
    table_id: int | None = Field(default=None, gt=0)
    reservation_date: datetime | None = None
    guests_count: int | None = Field(default=None, gt=0)
    status: str | None = Field(default=None, min_length=1, max_length=30)
    notes: str | None = None


class ReservationResponse(BaseModel):
    id: int
    user_id: int
    table_id: int
    reservation_date: datetime
    guests_count: int
    status: str
    notes: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
