from pydantic import BaseModel, ConfigDict, Field, field_validator


class AddressCreate(BaseModel):
    user_id: int = Field(gt=0)
    label: str = Field(min_length=1, max_length=50)
    city: str = Field(min_length=1, max_length=100)
    street: str = Field(min_length=1, max_length=255)
    building: str | None = Field(default=None, max_length=50)
    details: str | None = Field(default=None, max_length=255)
    is_default: bool = False

    @field_validator("label", "city", "street")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be empty")
        return value


class AddressUpdate(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=50)
    city: str | None = Field(default=None, min_length=1, max_length=100)
    street: str | None = Field(default=None, min_length=1, max_length=255)
    building: str | None = Field(default=None, max_length=50)
    details: str | None = Field(default=None, max_length=255)
    is_default: bool | None = None

    @field_validator("label", "city", "street")
    @classmethod
    def validate_required_text(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("This field cannot be empty")
        return value


class AddressResponse(BaseModel):
    id: int
    user_id: int
    label: str
    city: str
    street: str
    building: str | None
    details: str | None
    is_default: bool

    model_config = ConfigDict(from_attributes=True)
