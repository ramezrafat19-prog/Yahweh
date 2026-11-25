from pydantic import BaseModel, ConfigDict, Field


class RestaurantTableCreate(BaseModel):
    table_number: int = Field(gt=0)
    capacity: int = Field(gt=0)
    location: str | None = Field(default=None, max_length=100)
    is_active: bool = True


class RestaurantTableUpdate(BaseModel):
    table_number: int | None = Field(default=None, gt=0)
    capacity: int | None = Field(default=None, gt=0)
    location: str | None = Field(default=None, max_length=100)
    is_active: bool | None = None


class RestaurantTableResponse(BaseModel):
    id: int
    table_number: int
    capacity: int
    location: str | None
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
