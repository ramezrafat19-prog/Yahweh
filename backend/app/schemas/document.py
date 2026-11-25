from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    source: str | None = Field(default=None, max_length=500)
    source_type: str = Field(min_length=1, max_length=50)
    content: str = Field(min_length=1)
    processing_status: str = Field(default="pending", min_length=1, max_length=30)

    @field_validator("title", "source_type", "content")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be empty")
        return value


class DocumentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    source: str | None = Field(default=None, max_length=500)
    source_type: str | None = Field(default=None, min_length=1, max_length=50)
    content: str | None = Field(default=None, min_length=1)
    processing_status: str | None = Field(default=None, min_length=1, max_length=30)

    @field_validator("title", "source_type", "content")
    @classmethod
    def validate_required_text(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("This field cannot be empty")
        return value


class DocumentResponse(BaseModel):
    id: int
    title: str
    source: str | None
    source_type: str
    content: str
    processing_status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
