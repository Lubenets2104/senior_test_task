from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.activity import ActivityType


class ActivityCreate(BaseModel):
    """Activity creation request (only for comments)."""
    
    type: ActivityType = Field(default=ActivityType.COMMENT)
    payload: dict[str, Any] = Field(default_factory=dict)


class ActivityResponse(BaseModel):
    """Activity response schema."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    deal_id: int
    author_id: int | None
    type: ActivityType
    payload: dict[str, Any]
    created_at: datetime
