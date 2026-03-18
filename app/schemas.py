from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class FeedbackCreate(BaseModel):
    topic_id: str
    content: str = Field(..., min_length=1, max_length=10000)
    source: str = "online"
    session_name: Optional[str] = None


class FeedbackResponse(BaseModel):
    id: str
    topic_id: str
    content: str
    source: str
    session_name: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class TopicResponse(BaseModel):
    id: str
    name: str
    category: Optional[str]
    description: Optional[str]
    active: bool

    class Config:
        from_attributes = True
