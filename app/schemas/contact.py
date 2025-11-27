from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ContactCreate(BaseModel):
    """Contact creation request."""
    
    name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=50)


class ContactUpdate(BaseModel):
    """Contact update request."""
    
    name: str | None = Field(default=None, min_length=1, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=50)


class ContactResponse(BaseModel):
    """Contact response schema."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    organization_id: int
    owner_id: int | None
    name: str
    email: str | None
    phone: str | None
    created_at: datetime


class ContactListParams(BaseModel):
    """Contact list query parameters."""
    
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    search: str | None = None
    owner_id: int | None = None
