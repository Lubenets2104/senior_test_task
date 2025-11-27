from datetime import date
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task
from app.repositories.base import BaseRepository


class TaskRepository(BaseRepository[Task]):
    """Repository for Task model."""

    model = Task

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(db)

    async def get_by_deal(
        self,
        deal_id: int,
        *,
        only_open: bool = False,
        due_before: date | None = None,
        due_after: date | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> Sequence[Task]:
        """Get tasks for a deal with optional filters."""
        query = select(Task).where(Task.deal_id == deal_id)

        if only_open:
            query = query.where(Task.is_done == False)  # noqa: E712

        if due_before is not None:
            query = query.where(Task.due_date <= due_before)

        if due_after is not None:
            query = query.where(Task.due_date >= due_after)

        query = query.order_by(Task.due_date.asc().nullsfirst(), Task.created_at.desc())
        query = query.offset(skip).limit(limit)

        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_by_organization(
        self,
        organization_id: int,
        *,
        deal_id: int | None = None,
        only_open: bool = False,
        due_before: date | None = None,
        due_after: date | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> Sequence[Task]:
        """Get tasks for an organization (through deals)."""
        from app.models.deal import Deal

        query = (
            select(Task)
            .join(Deal, Task.deal_id == Deal.id)
            .where(Deal.organization_id == organization_id)
        )

        if deal_id is not None:
            query = query.where(Task.deal_id == deal_id)

        if only_open:
            query = query.where(Task.is_done == False)  # noqa: E712

        if due_before is not None:
            query = query.where(Task.due_date <= due_before)

        if due_after is not None:
            query = query.where(Task.due_date >= due_after)

        query = query.order_by(Task.due_date.asc().nullsfirst(), Task.created_at.desc())
        query = query.offset(skip).limit(limit)

        result = await self.db.execute(query)
        return result.scalars().all()
