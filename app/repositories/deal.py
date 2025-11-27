from decimal import Decimal
from typing import Any, Sequence

from sqlalchemy import Select, asc, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.deal import Deal, DealStage, DealStatus
from app.repositories.base import BaseRepository


class DealRepository(BaseRepository[Deal]):
    """Repository for Deal model."""

    model = Deal

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(db)

    async def get_by_organization(
        self,
        organization_id: int,
        *,
        status: list[DealStatus] | None = None,
        stage: DealStage | None = None,
        owner_id: int | None = None,
        min_amount: Decimal | None = None,
        max_amount: Decimal | None = None,
        order_by: str = "created_at",
        order: str = "desc",
        skip: int = 0,
        limit: int = 100,
    ) -> Sequence[Deal]:
        """Get deals for an organization with optional filters."""
        query = select(Deal).where(Deal.organization_id == organization_id)

        if status:
            query = query.where(Deal.status.in_(status))

        if stage:
            query = query.where(Deal.stage == stage)

        if owner_id is not None:
            query = query.where(Deal.owner_id == owner_id)

        if min_amount is not None:
            query = query.where(Deal.amount >= min_amount)

        if max_amount is not None:
            query = query.where(Deal.amount <= max_amount)

        # Apply ordering
        order_column = getattr(Deal, order_by, Deal.created_at)
        if order == "asc":
            query = query.order_by(asc(order_column))
        else:
            query = query.order_by(desc(order_column))

        query = query.offset(skip).limit(limit)

        result = await self.db.execute(query)
        return result.scalars().all()

    async def count_by_organization(
        self,
        organization_id: int,
        *,
        status: list[DealStatus] | None = None,
        stage: DealStage | None = None,
        owner_id: int | None = None,
        min_amount: Decimal | None = None,
        max_amount: Decimal | None = None,
    ) -> int:
        """Count deals for an organization with optional filters."""
        query: Select[tuple[Deal]] = select(Deal).where(
            Deal.organization_id == organization_id
        )

        if status:
            query = query.where(Deal.status.in_(status))

        if stage:
            query = query.where(Deal.stage == stage)

        if owner_id is not None:
            query = query.where(Deal.owner_id == owner_id)

        if min_amount is not None:
            query = query.where(Deal.amount >= min_amount)

        if max_amount is not None:
            query = query.where(Deal.amount <= max_amount)

        return await self.count(query)

    async def get_summary_by_status(
        self, organization_id: int
    ) -> dict[str, dict[str, Any]]:
        """Get deals summary grouped by status."""
        result = await self.db.execute(
            select(
                Deal.status,
                func.count(Deal.id).label("count"),
                func.sum(Deal.amount).label("total_amount"),
            )
            .where(Deal.organization_id == organization_id)
            .group_by(Deal.status)
        )
        
        summary = {}
        for row in result.all():
            summary[row.status] = {
                "count": row.count,
                "total_amount": float(row.total_amount or 0),
            }
        return summary

    async def get_won_avg_amount(self, organization_id: int) -> float:
        """Get average amount for won deals."""
        result = await self.db.execute(
            select(func.avg(Deal.amount))
            .where(
                Deal.organization_id == organization_id,
                Deal.status == DealStatus.WON,
            )
        )
        avg = result.scalar()
        return float(avg) if avg else 0.0

    async def count_new_deals_since(
        self, organization_id: int, since_date: Any
    ) -> int:
        """Count new deals created since a specific date."""
        result = await self.db.execute(
            select(func.count(Deal.id))
            .where(
                Deal.organization_id == organization_id,
                Deal.created_at >= since_date,
            )
        )
        return result.scalar() or 0

    async def get_funnel_stats(
        self, organization_id: int
    ) -> list[dict[str, Any]]:
        """Get deal counts by stage for funnel analytics."""
        result = await self.db.execute(
            select(
                Deal.stage,
                func.count(Deal.id).label("count"),
            )
            .where(Deal.organization_id == organization_id)
            .group_by(Deal.stage)
        )
        
        stats = []
        for row in result.all():
            stats.append({
                "stage": row.stage,
                "count": row.count,
            })
        return stats
