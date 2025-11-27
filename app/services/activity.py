from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import NotFoundError, ValidationError
from app.models.activity import Activity, ActivityType
from app.models.organization import OrganizationMember
from app.repositories.activity import ActivityRepository
from app.repositories.deal import DealRepository
from app.schemas.activity import ActivityCreate


class ActivityService:
    """Activity (timeline) management service."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.activity_repo = ActivityRepository(db)
        self.deal_repo = DealRepository(db)

    async def get_deal_activities(
        self,
        deal_id: int,
        organization_id: int,
        skip: int = 0,
        limit: int = 100,
    ) -> Sequence[Activity]:
        """Get activities for a deal."""
        # Verify deal belongs to organization
        deal = await self.deal_repo.get_by_id(deal_id)
        if not deal or deal.organization_id != organization_id:
            raise NotFoundError("Deal", deal_id)

        return await self.activity_repo.get_by_deal(deal_id, skip=skip, limit=limit)

    async def create_comment(
        self,
        deal_id: int,
        organization_id: int,
        data: ActivityCreate,
        current_member: OrganizationMember,
    ) -> Activity:
        """Create a comment activity."""
        # Verify deal belongs to organization
        deal = await self.deal_repo.get_by_id(deal_id)
        if not deal or deal.organization_id != organization_id:
            raise NotFoundError("Deal", deal_id)

        # Only comments can be created manually
        if data.type != ActivityType.COMMENT:
            raise ValidationError(
                "Only comment activities can be created manually",
                details={"type": data.type.value},
            )

        # Validate payload has text
        if "text" not in data.payload or not data.payload["text"]:
            raise ValidationError(
                "Comment must have text",
                details={"payload": data.payload},
            )

        return await self.activity_repo.create_comment(
            deal_id=deal_id,
            author_id=current_member.user_id,
            text=data.payload["text"],
        )
