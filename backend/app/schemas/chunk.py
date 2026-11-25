from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ChunkCreate(BaseModel):
    document_id: int = Field(gt=0)
    chunk_index: int = Field(ge=0)
    content: str = Field(min_length=1)
    token_count: int | None = Field(default=None, ge=0)
    extra_data: dict[str, Any] | None = None


class ChunkUpdate(BaseModel):
    document_id: int | None = Field(default=None, gt=0)
    chunk_index: int | None = Field(default=None, ge=0)
    content: str | None = Field(default=None, min_length=1)
    token_count: int | None = Field(default=None, ge=0)
    extra_data: dict[str, Any] | None = None


class ChunkResponse(BaseModel):
    id: int
    document_id: int
    chunk_index: int
    content: str
    token_count: int | None
    extra_data: dict[str, Any] | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
