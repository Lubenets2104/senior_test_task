from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.deal import DealStage, DealStatus


class DealCreate(BaseModel):
    """Deal creation request."""
    
    contact_id: int
    title: str = Field(..., min_length=1, max_length=255)
    amount: Decimal = Field(default=Decimal("0"), ge=0)
    currency: str = Field(default="USD", min_length=3, max_length=3)


class DealUpdate(BaseModel):
    """Deal update request."""
    
    title: str | None = Field(default=None, min_length=1, max_length=255)
    amount: Decimal | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    status: DealStatus | None = None
    stage: DealStage | None = None
    contact_id: int | None = None


class DealResponse(BaseModel):
    """Deal response schema."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    organization_id: int
    contact_id: int
    owner_id: int | None
    title: str
    amount: Decimal
    currency: str
    status: DealStatus
    stage: DealStage
    created_at: datetime
    updated_at: datetime


class DealListParams(BaseModel):
    """Deal list query parameters."""
    
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    status: list[DealStatus] | None = None
    stage: DealStage | None = None
    owner_id: int | None = None
    min_amount: Decimal | None = None
    max_amount: Decimal | None = None
    order_by: str = Field(default="created_at")
    order: str = Field(default="desc", pattern="^(asc|desc)$")
