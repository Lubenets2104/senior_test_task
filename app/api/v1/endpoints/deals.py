"""Deal management endpoints."""
from decimal import Decimal

from fastapi import APIRouter, Query, status

from app.api.v1.dependencies import DBSession, OrgContext
from app.models.deal import DealStage, DealStatus
from app.schemas.base import PaginatedResponse
from app.schemas.deal import DealCreate, DealListParams, DealResponse, DealUpdate
from app.services.deal import DealService

router = APIRouter()


@router.get(
    "",
    response_model=PaginatedResponse[DealResponse],
    summary="List deals",
    description="""
Get all deals for the organization with optional filters.

**Filters:**
- `status`: Filter by deal status (can specify multiple)
- `stage`: Filter by pipeline stage
- `owner_id`: Filter by deal owner (requires manager+ role)
- `min_amount`, `max_amount`: Filter by amount range

**Sorting:**
- `order_by`: Field to sort by (created_at, amount, updated_at)
- `order`: Sort direction (asc, desc)
    """,
    responses={
        200: {"description": "Paginated list of deals"},
        401: {"description": "Not authenticated"},
        403: {"description": "Not a member of the organization"},
    },
)
async def list_deals(
    org_context: OrgContext,
    db: DBSession,
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    status: list[DealStatus] | None = Query(default=None, description="Filter by status"),
    stage: DealStage | None = Query(default=None, description="Filter by stage"),
    owner_id: int | None = Query(default=None, description="Filter by owner"),
    min_amount: Decimal | None = Query(default=None, description="Minimum amount"),
    max_amount: Decimal | None = Query(default=None, description="Maximum amount"),
    order_by: str = Query(default="created_at", description="Sort field"),
    order: str = Query(default="desc", pattern="^(asc|desc)$", description="Sort order"),
) -> PaginatedResponse[DealResponse]:
    params = DealListParams(
        page=page,
        page_size=page_size,
        status=status,
        stage=stage,
        owner_id=owner_id,
        min_amount=min_amount,
        max_amount=max_amount,
        order_by=order_by,
        order=order,
    )

    service = DealService(db)
    deals, total = await service.list_deals(
        org_context.organization_id,
        params,
        org_context,
    )

    items = [DealResponse.model_validate(d) for d in deals]
    return PaginatedResponse.create(items, total, page, page_size)


@router.get(
    "/{deal_id}",
    response_model=DealResponse,
    summary="Get deal by ID",
    responses={
        200: {"description": "Deal details"},
        401: {"description": "Not authenticated"},
        403: {"description": "Not a member of the organization"},
        404: {"description": "Deal not found"},
    },
)
async def get_deal(
    deal_id: int,
    org_context: OrgContext,
    db: DBSession,
) -> DealResponse:
    """Get a deal by ID."""
    service = DealService(db)
    deal = await service.get_deal(deal_id, org_context.organization_id)
    return DealResponse.model_validate(deal)


@router.post(
    "",
    response_model=DealResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create new deal",
    description="""
Create a new deal linked to a contact.

**Default values:**
- `status`: new
- `stage`: qualification
- `currency`: USD
- `amount`: 0

**Validation:**
- Contact must belong to the same organization
    """,
    responses={
        201: {"description": "Deal created successfully"},
        400: {"description": "Invalid contact or validation error"},
        401: {"description": "Not authenticated"},
        403: {"description": "Not a member of the organization"},
    },
)
async def create_deal(
    data: DealCreate,
    org_context: OrgContext,
    db: DBSession,
) -> DealResponse:
    service = DealService(db)
    deal = await service.create_deal(
        org_context.organization_id,
        data,
        org_context,
    )
    return DealResponse.model_validate(deal)


@router.patch(
    "/{deal_id}",
    response_model=DealResponse,
    summary="Update deal",
    description="""
Update a deal.

**Business Rules:**
- Cannot set status to `won` if amount ≤ 0
- Members can only update their own deals
- Stage rollback (moving backward) requires admin/owner role
- Status/stage changes automatically create Activity records

**Stage Order:**
qualification → proposal → negotiation → closed
    """,
    responses={
        200: {"description": "Deal updated successfully"},
        400: {"description": "Validation error or business rule violation"},
        401: {"description": "Not authenticated"},
        403: {"description": "Not authorized to update this deal"},
        404: {"description": "Deal not found"},
    },
)
async def update_deal(
    deal_id: int,
    data: DealUpdate,
    org_context: OrgContext,
    db: DBSession,
) -> DealResponse:
    service = DealService(db)
    deal = await service.update_deal(
        deal_id,
        org_context.organization_id,
        data,
        org_context,
    )
    return DealResponse.model_validate(deal)


@router.delete(
    "/{deal_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete deal",
    description="Delete a deal. Members can only delete their own deals.",
    responses={
        204: {"description": "Deal deleted successfully"},
        401: {"description": "Not authenticated"},
        403: {"description": "Not authorized to delete this deal"},
        404: {"description": "Deal not found"},
    },
)
async def delete_deal(
    deal_id: int,
    org_context: OrgContext,
    db: DBSession,
) -> None:
    service = DealService(db)
    await service.delete_deal(
        deal_id,
        org_context.organization_id,
        org_context,
    )
