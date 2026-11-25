from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ConversationCreate(BaseModel):
    user_id: int = Field(gt=0)
    title: str | None = Field(default=None, max_length=255)


class ConversationUpdate(BaseModel):
    user_id: int | None = Field(default=None, gt=0)
    title: str | None = Field(default=None, max_length=255)


class ConversationResponse(BaseModel):
    id: int
    user_id: int
    title: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
