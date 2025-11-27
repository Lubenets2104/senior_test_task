"""Analytics and reporting endpoints."""
from fastapi import APIRouter

from app.api.v1.dependencies import DBSession, OrgContext
from app.schemas.analytics import DealsFunnelResponse, DealsSummaryResponse
from app.services.analytics import AnalyticsService

router = APIRouter()


@router.get(
    "/deals/summary",
    response_model=DealsSummaryResponse,
    summary="Get deals summary",
    description="""
Get summary analytics for all deals in the organization.

**Metrics:**
- **by_status**: Count and total amount grouped by deal status
- **won_avg_amount**: Average amount of won deals
- **new_deals_last_30_days**: Number of deals created in the last 30 days

**Response Example:**
```json
{
  "by_status": {
    "new": {"count": 10, "total_amount": 50000},
    "in_progress": {"count": 5, "total_amount": 75000},
    "won": {"count": 8, "total_amount": 120000},
    "lost": {"count": 3, "total_amount": 15000}
  },
  "won_avg_amount": 15000.0,
  "new_deals_last_30_days": 7
}
```

**Caching:**
Results are cached for 60 seconds.
    """,
    responses={
        200: {"description": "Deals summary"},
        401: {"description": "Not authenticated"},
        403: {"description": "Not a member of the organization"},
    },
)
async def get_deals_summary(
    org_context: OrgContext,
    db: DBSession,
) -> DealsSummaryResponse:
    service = AnalyticsService(db)
    return await service.get_deals_summary(org_context.organization_id)


@router.get(
    "/deals/funnel",
    response_model=DealsFunnelResponse,
    summary="Get sales funnel",
    description="""
Get sales funnel analytics showing deal distribution across pipeline stages.

**Metrics:**
- **stage**: Pipeline stage name
- **count**: Number of deals in the stage
- **conversion_to_next**: Percentage of deals that moved to the next stage

**Stage Order:**
1. qualification
2. proposal
3. negotiation
4. closed

**Response Example:**
```json
{
  "stages": [
    {"stage": "qualification", "count": 15, "conversion_to_next": 66.7},
    {"stage": "proposal", "count": 10, "conversion_to_next": 80.0},
    {"stage": "negotiation", "count": 8, "conversion_to_next": 75.0},
    {"stage": "closed", "count": 6, "conversion_to_next": null}
  ]
}
```

**Note:** The last stage (closed) always has `conversion_to_next: null`.

**Caching:**
Results are cached for 60 seconds.
    """,
    responses={
        200: {"description": "Sales funnel data"},
        401: {"description": "Not authenticated"},
        403: {"description": "Not a member of the organization"},
    },
)
async def get_deals_funnel(
    org_context: OrgContext,
    db: DBSession,
) -> DealsFunnelResponse:
    service = AnalyticsService(db)
    return await service.get_deals_funnel(org_context.organization_id)
