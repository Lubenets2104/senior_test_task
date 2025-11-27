from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.organization import Role


class OrganizationCreate(BaseModel):
    """Organization creation request."""
    
    name: str = Field(..., min_length=1, max_length=255)


class OrganizationResponse(BaseModel):
    """Organization response schema."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    name: str
    created_at: datetime


class OrganizationMemberCreate(BaseModel):
    """Add member to organization request."""
    
    email: EmailStr
    role: Role = Role.MEMBER


class OrganizationMemberUpdate(BaseModel):
    """Update member role request."""
    
    role: Role


class OrganizationMemberResponse(BaseModel):
    """Organization member response schema."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    organization_id: int
    user_id: int
    role: Role
    created_at: datetime
    
    # Nested objects (optional, loaded via relationships)
    user_name: str | None = None
    user_email: str | None = None
    organization_name: str | None = None


class UserOrganizationsResponse(BaseModel):
    """Response with user's organizations."""
    
    organizations: list[OrganizationMemberResponse]
