from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import cached, invalidate_cache
from app.models.deal import DealStage, DealStatus, STAGE_ORDER
from app.repositories.deal import DealRepository
from app.schemas.analytics import (
    DealsFunnelResponse,
    DealsSummaryResponse,
    FunnelStage,
    StatusSummary,
)


class AnalyticsService:
    """Analytics service with caching."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.deal_repo = DealRepository(db)

    async def get_deals_summary(
        self, organization_id: int
    ) -> DealsSummaryResponse:
        """Get deals summary with caching."""
        # Get summary by status
        summary_data = await self.deal_repo.get_summary_by_status(organization_id)

        # Convert to StatusSummary objects
        by_status = {}
        for status in DealStatus:
            status_key = status.value
            if status_key in summary_data:
                by_status[status_key] = StatusSummary(
                    count=summary_data[status_key]["count"],
                    total_amount=summary_data[status_key]["total_amount"],
                )
            else:
                by_status[status_key] = StatusSummary(count=0, total_amount=0)

        # Get average for won deals
        won_avg = await self.deal_repo.get_won_avg_amount(organization_id)

        # Count new deals in last 30 days
        thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
        new_deals_count = await self.deal_repo.count_new_deals_since(
            organization_id, thirty_days_ago
        )

        return DealsSummaryResponse(
            by_status=by_status,
            won_avg_amount=won_avg,
            new_deals_last_30_days=new_deals_count,
        )

    async def get_deals_funnel(
        self, organization_id: int
    ) -> DealsFunnelResponse:
        """Get deals funnel analytics."""
        # Get counts by stage
        stats = await self.deal_repo.get_funnel_stats(organization_id)

        # Create stage counts dict
        stage_counts: dict[str, int] = {}
        for stat in stats:
            stage_value = stat["stage"]
            if hasattr(stage_value, "value"):
                stage_value = stage_value.value
            stage_counts[stage_value] = stat["count"]

        # Build funnel response with conversion rates
        stages = []
        sorted_stages = sorted(
            DealStage,
            key=lambda s: STAGE_ORDER.get(s, 0)
        )

        for i, stage in enumerate(sorted_stages):
            stage_value = stage.value
            count = stage_counts.get(stage_value, 0)

            # Calculate conversion to next stage
            conversion: float | None = None
            if i < len(sorted_stages) - 1:
                next_stage = sorted_stages[i + 1]
                next_count = stage_counts.get(next_stage.value, 0)
                if count > 0:
                    conversion = round((next_count / count) * 100, 1)
                else:
                    conversion = 0.0

            stages.append(FunnelStage(
                stage=stage_value,
                count=count,
                conversion_to_next=conversion,
            ))

        return DealsFunnelResponse(stages=stages)


def invalidate_analytics_cache(organization_id: int) -> None:
    """Invalidate analytics cache for an organization."""
    invalidate_cache(f"analytics:org:{organization_id}")
