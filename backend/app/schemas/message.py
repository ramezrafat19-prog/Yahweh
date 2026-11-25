from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MessageCreate(BaseModel):
    conversation_id: int = Field(gt=0)
    role: str = Field(min_length=1, max_length=20)
    content: str = Field(min_length=1)

    @field_validator("role", "content")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be empty")
        return value


class MessageUpdate(BaseModel):
    conversation_id: int | None = Field(default=None, gt=0)
    role: str | None = Field(default=None, min_length=1, max_length=20)
    content: str | None = Field(default=None, min_length=1)

    @field_validator("role", "content")
    @classmethod
    def validate_required_text(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("This field cannot be empty")
        return value


class MessageResponse(BaseModel):
    id: int
    conversation_id: int
    role: str
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
