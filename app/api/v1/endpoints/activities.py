from fastapi import APIRouter, Query, status

from app.api.v1.dependencies import DBSession, OrgContext
from app.schemas.activity import ActivityCreate, ActivityResponse
from app.services.activity import ActivityService

router = APIRouter()


@router.get(
    "/deals/{deal_id}/activities",
    response_model=list[ActivityResponse],
    summary="Get deal activities",
)
async def get_deal_activities(
    deal_id: int,
    org_context: OrgContext,
    db: DBSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
) -> list[ActivityResponse]:
    """
    Get all activities (timeline) for a deal.
    """
    skip = (page - 1) * page_size

    service = ActivityService(db)
    activities = await service.get_deal_activities(
        deal_id,
        org_context.organization_id,
        skip=skip,
        limit=page_size,
    )

    return [ActivityResponse.model_validate(a) for a in activities]


@router.post(
    "/deals/{deal_id}/activities",
    response_model=ActivityResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add comment to deal",
)
async def create_deal_activity(
    deal_id: int,
    data: ActivityCreate,
    org_context: OrgContext,
    db: DBSession,
) -> ActivityResponse:
    """
    Add a comment activity to a deal.
    Only comment type can be created manually.
    """
    service = ActivityService(db)
    activity = await service.create_comment(
        deal_id,
        org_context.organization_id,
        data,
        org_context,
    )
    return ActivityResponse.model_validate(activity)
