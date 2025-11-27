from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import ConflictError, ForbiddenError, NotFoundError
from app.models.contact import Contact
from app.models.organization import OrganizationMember, Role
from app.repositories.contact import ContactRepository
from app.schemas.contact import ContactCreate, ContactListParams, ContactUpdate


class ContactService:
    """Contact management service."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.contact_repo = ContactRepository(db)

    async def list_contacts(
        self,
        organization_id: int,
        params: ContactListParams,
        current_member: OrganizationMember,
    ) -> tuple[Sequence[Contact], int]:
        """List contacts with filters."""
        # Members can only filter by their own contacts, unless manager+
        owner_id = params.owner_id
        if current_member.role == Role.MEMBER:
            owner_id = current_member.user_id

        skip = (params.page - 1) * params.page_size

        contacts = await self.contact_repo.get_by_organization(
            organization_id,
            search=params.search,
            owner_id=owner_id,
            skip=skip,
            limit=params.page_size,
        )

        total = await self.contact_repo.count_by_organization(
            organization_id,
            search=params.search,
            owner_id=owner_id,
        )

        return contacts, total

    async def get_contact(
        self,
        contact_id: int,
        organization_id: int,
    ) -> Contact:
        """Get a contact by ID."""
        contact = await self.contact_repo.get_by_id(contact_id)
        if not contact or contact.organization_id != organization_id:
            raise NotFoundError("Contact", contact_id)
        return contact

    async def create_contact(
        self,
        organization_id: int,
        data: ContactCreate,
        current_member: OrganizationMember,
    ) -> Contact:
        """Create a new contact."""
        return await self.contact_repo.create(
            organization_id=organization_id,
            owner_id=current_member.user_id,
            name=data.name,
            email=data.email,
            phone=data.phone,
        )

    async def update_contact(
        self,
        contact_id: int,
        organization_id: int,
        data: ContactUpdate,
        current_member: OrganizationMember,
    ) -> Contact:
        """Update a contact."""
        contact = await self.get_contact(contact_id, organization_id)

        # Members can only edit their own contacts
        if (
            current_member.role == Role.MEMBER
            and contact.owner_id != current_member.user_id
        ):
            raise ForbiddenError("You can only edit your own contacts")

        update_data = data.model_dump(exclude_unset=True)
        if update_data:
            contact = await self.contact_repo.update(contact, **update_data)

        return contact

    async def delete_contact(
        self,
        contact_id: int,
        organization_id: int,
        current_member: OrganizationMember,
    ) -> None:
        """Delete a contact."""
        contact = await self.get_contact(contact_id, organization_id)

        # Members can only delete their own contacts
        if (
            current_member.role == Role.MEMBER
            and contact.owner_id != current_member.user_id
        ):
            raise ForbiddenError("You can only delete your own contacts")

        # Check if contact has deals
        if await self.contact_repo.has_deals(contact_id):
            raise ConflictError(
                "Cannot delete contact with associated deals",
                details={"contact_id": contact_id},
            )

        await self.contact_repo.delete(contact)
