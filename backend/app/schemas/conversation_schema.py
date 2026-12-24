from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime


class ConversationCreate(BaseModel):
    title: Optional[str] = Field(default="New Conversation", max_length=255)

    @field_validator("title")
    @classmethod
    def reject_nul(cls, v: Optional[str]) -> Optional[str]:
        if v and "\x00" in v:
            raise ValueError("must not contain NUL characters")
        return v


class ConversationUpdate(BaseModel):
    title: Optional[str] = None
    summary: Optional[str] = None


class ConversationResponse(BaseModel):
    id: str
    title: str
    summary: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
