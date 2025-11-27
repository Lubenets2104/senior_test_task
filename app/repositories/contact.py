from typing import Sequence

from sqlalchemy import Select, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.contact import Contact
from app.repositories.base import BaseRepository


class ContactRepository(BaseRepository[Contact]):
    """Repository for Contact model."""

    model = Contact

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(db)

    async def get_by_organization(
        self,
        organization_id: int,
        *,
        search: str | None = None,
        owner_id: int | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> Sequence[Contact]:
        """Get contacts for an organization with optional filters."""
        query = select(Contact).where(Contact.organization_id == organization_id)

        if search:
            search_pattern = f"%{search}%"
            query = query.where(
                or_(
                    Contact.name.ilike(search_pattern),
                    Contact.email.ilike(search_pattern),
                )
            )

        if owner_id is not None:
            query = query.where(Contact.owner_id == owner_id)

        query = query.order_by(Contact.created_at.desc())
        query = query.offset(skip).limit(limit)

        result = await self.db.execute(query)
        return result.scalars().all()

    async def count_by_organization(
        self,
        organization_id: int,
        *,
        search: str | None = None,
        owner_id: int | None = None,
    ) -> int:
        """Count contacts for an organization with optional filters."""
        query: Select[tuple[Contact]] = select(Contact).where(
            Contact.organization_id == organization_id
        )

        if search:
            search_pattern = f"%{search}%"
            query = query.where(
                or_(
                    Contact.name.ilike(search_pattern),
                    Contact.email.ilike(search_pattern),
                )
            )

        if owner_id is not None:
            query = query.where(Contact.owner_id == owner_id)

        return await self.count(query)

    async def has_deals(self, contact_id: int) -> bool:
        """Check if contact has any associated deals."""
        from app.models.deal import Deal
        
        result = await self.db.execute(
            select(Deal.id).where(Deal.contact_id == contact_id).limit(1)
        )
        return result.scalar_one_or_none() is not None
