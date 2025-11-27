from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class TaskCreate(BaseModel):
    """Task creation request."""
    
    deal_id: int
    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    due_date: date | None = None


class TaskUpdate(BaseModel):
    """Task update request."""
    
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    due_date: date | None = None
    is_done: bool | None = None


class TaskResponse(BaseModel):
    """Task response schema."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    deal_id: int
    title: str
    description: str | None
    due_date: date | None
    is_done: bool
    created_at: datetime


class TaskListParams(BaseModel):
    """Task list query parameters."""
    
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    deal_id: int | None = None
    only_open: bool = False
    due_before: date | None = None
    due_after: date | None = None
