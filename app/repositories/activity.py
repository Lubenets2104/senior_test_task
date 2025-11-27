from typing import Any, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.activity import Activity, ActivityType
from app.repositories.base import BaseRepository


class ActivityRepository(BaseRepository[Activity]):
    """Repository for Activity model."""

    model = Activity

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(db)

    async def get_by_deal(
        self,
        deal_id: int,
        *,
        skip: int = 0,
        limit: int = 100,
    ) -> Sequence[Activity]:
        """Get activities for a deal, ordered by creation time desc."""
        query = (
            select(Activity)
            .where(Activity.deal_id == deal_id)
            .order_by(Activity.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(query)
        return result.scalars().all()

    async def create_status_changed(
        self,
        deal_id: int,
        author_id: int | None,
        old_status: str,
        new_status: str,
    ) -> Activity:
        """Create a status changed activity."""
        return await self.create(
            deal_id=deal_id,
            author_id=author_id,
            type=ActivityType.STATUS_CHANGED,
            payload={"old_status": old_status, "new_status": new_status},
        )

    async def create_stage_changed(
        self,
        deal_id: int,
        author_id: int | None,
        old_stage: str,
        new_stage: str,
    ) -> Activity:
        """Create a stage changed activity."""
        return await self.create(
            deal_id=deal_id,
            author_id=author_id,
            type=ActivityType.STAGE_CHANGED,
            payload={"old_stage": old_stage, "new_stage": new_stage},
        )

    async def create_task_created(
        self,
        deal_id: int,
        author_id: int | None,
        task_title: str,
    ) -> Activity:
        """Create a task created activity."""
        return await self.create(
            deal_id=deal_id,
            author_id=author_id,
            type=ActivityType.TASK_CREATED,
            payload={"task_title": task_title},
        )

    async def create_comment(
        self,
        deal_id: int,
        author_id: int,
        text: str,
    ) -> Activity:
        """Create a comment activity."""
        return await self.create(
            deal_id=deal_id,
            author_id=author_id,
            type=ActivityType.COMMENT,
            payload={"text": text},
        )
