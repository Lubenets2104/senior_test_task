from app.schemas.base import PaginatedResponse, PaginationParams
from app.schemas.auth import RefreshTokenRequest, TokenResponse, UserLogin, UserRegister
from app.schemas.user import UserResponse
from app.schemas.organization import (
    OrganizationCreate,
    OrganizationResponse,
    OrganizationMemberCreate,
    OrganizationMemberResponse,
    OrganizationMemberUpdate,
    UserOrganizationsResponse,
)
from app.schemas.contact import (
    ContactCreate,
    ContactUpdate,
    ContactResponse,
    ContactListParams,
)
from app.schemas.deal import (
    DealCreate,
    DealUpdate,
    DealResponse,
    DealListParams,
)
from app.schemas.task import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskListParams,
)
from app.schemas.activity import (
    ActivityCreate,
    ActivityResponse,
)
from app.schemas.analytics import (
    DealsSummaryResponse,
    DealsFunnelResponse,
    FunnelStage,
    StatusSummary,
)

__all__ = [
    # Base
    "PaginatedResponse",
    "PaginationParams",
    # Auth
    "RefreshTokenRequest",
    "TokenResponse",
    "UserLogin",
    "UserRegister",
    # User
    "UserResponse",
    # Organization
    "OrganizationCreate",
    "OrganizationResponse",
    "OrganizationMemberCreate",
    "OrganizationMemberResponse",
    "OrganizationMemberUpdate",
    "UserOrganizationsResponse",
    # Contact
    "ContactCreate",
    "ContactUpdate",
    "ContactResponse",
    "ContactListParams",
    # Deal
    "DealCreate",
    "DealUpdate",
    "DealResponse",
    "DealListParams",
    # Task
    "TaskCreate",
    "TaskUpdate",
    "TaskResponse",
    "TaskListParams",
    # Activity
    "ActivityCreate",
    "ActivityResponse",
    # Analytics
    "DealsSummaryResponse",
    "DealsFunnelResponse",
    "FunnelStage",
    "StatusSummary",
]
