from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.organization import Organization, OrganizationMember, Role
from app.repositories.base import BaseRepository


class OrganizationRepository(BaseRepository[Organization]):
    """Repository for Organization model."""

    model = Organization

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(db)


class OrganizationMemberRepository(BaseRepository[OrganizationMember]):
    """Repository for OrganizationMember model."""

    model = OrganizationMember

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(db)

    async def get_membership(
        self, user_id: int, organization_id: int
    ) -> OrganizationMember | None:
        """Get user's membership in an organization."""
        result = await self.db.execute(
            select(OrganizationMember)
            .where(
                OrganizationMember.user_id == user_id,
                OrganizationMember.organization_id == organization_id,
            )
            .options(selectinload(OrganizationMember.organization))
        )
        return result.scalar_one_or_none()

    async def get_user_organizations(
        self, user_id: int
    ) -> Sequence[OrganizationMember]:
        """Get all organizations for a user."""
        result = await self.db.execute(
            select(OrganizationMember)
            .where(OrganizationMember.user_id == user_id)
            .options(selectinload(OrganizationMember.organization))
        )
        return result.scalars().all()

    async def get_organization_members(
        self, organization_id: int
    ) -> Sequence[OrganizationMember]:
        """Get all members of an organization."""
        result = await self.db.execute(
            select(OrganizationMember)
            .where(OrganizationMember.organization_id == organization_id)
            .options(selectinload(OrganizationMember.user))
        )
        return result.scalars().all()

    async def add_member(
        self,
        organization_id: int,
        user_id: int,
        role: Role,
    ) -> OrganizationMember:
        """Add a member to an organization."""
        return await self.create(
            organization_id=organization_id,
            user_id=user_id,
            role=role,
        )

    async def is_member(self, user_id: int, organization_id: int) -> bool:
        """Check if user is a member of organization."""
        membership = await self.get_membership(user_id, organization_id)
        return membership is not None
