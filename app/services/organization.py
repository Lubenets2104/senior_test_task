from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import ConflictError, ForbiddenError, NotFoundError
from app.models.organization import Organization, OrganizationMember, Role
from app.repositories.organization import OrganizationMemberRepository, OrganizationRepository
from app.repositories.user import UserRepository
from app.schemas.organization import OrganizationCreate, OrganizationMemberCreate, OrganizationMemberUpdate


class OrganizationService:
    """Organization management service."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.org_repo = OrganizationRepository(db)
        self.member_repo = OrganizationMemberRepository(db)
        self.user_repo = UserRepository(db)

    async def get_user_organizations(
        self, user_id: int
    ) -> Sequence[OrganizationMember]:
        """Get all organizations for a user."""
        return await self.member_repo.get_user_organizations(user_id)

    async def create_organization(
        self, user_id: int, data: OrganizationCreate
    ) -> tuple[Organization, OrganizationMember]:
        """Create a new organization with user as owner."""
        organization = await self.org_repo.create(name=data.name)
        member = await self.member_repo.add_member(
            organization_id=organization.id,
            user_id=user_id,
            role=Role.OWNER,
        )
        return organization, member

    async def get_organization_members(
        self, organization_id: int
    ) -> Sequence[OrganizationMember]:
        """Get all members of an organization."""
        return await self.member_repo.get_organization_members(organization_id)

    async def add_member(
        self,
        organization_id: int,
        data: OrganizationMemberCreate,
        current_member: OrganizationMember,
    ) -> OrganizationMember:
        """Add a new member to the organization."""
        # Only admin/owner can add members
        if not current_member.is_admin_or_owner():
            raise ForbiddenError("Only admins and owners can add members")

        # Find user by email
        user = await self.user_repo.get_by_email(data.email)
        if not user:
            raise NotFoundError("User", data.email)

        # Check if already a member
        if await self.member_repo.is_member(user.id, organization_id):
            raise ConflictError("User is already a member of this organization")

        # Cannot add another owner
        if data.role == Role.OWNER:
            raise ForbiddenError("Cannot add another owner")

        return await self.member_repo.add_member(
            organization_id=organization_id,
            user_id=user.id,
            role=data.role,
        )

    async def update_member_role(
        self,
        organization_id: int,
        member_id: int,
        data: OrganizationMemberUpdate,
        current_member: OrganizationMember,
    ) -> OrganizationMember:
        """Update a member's role."""
        # Only admin/owner can change roles
        if not current_member.is_admin_or_owner():
            raise ForbiddenError("Only admins and owners can change roles")

        member = await self.member_repo.get_by_id(member_id)
        if not member or member.organization_id != organization_id:
            raise NotFoundError("Member", member_id)

        # Cannot change owner's role
        if member.role == Role.OWNER:
            raise ForbiddenError("Cannot change owner's role")

        # Cannot promote to owner
        if data.role == Role.OWNER:
            raise ForbiddenError("Cannot promote to owner")

        return await self.member_repo.update(member, role=data.role)

    async def remove_member(
        self,
        organization_id: int,
        member_id: int,
        current_member: OrganizationMember,
    ) -> None:
        """Remove a member from the organization."""
        # Only admin/owner can remove members
        if not current_member.is_admin_or_owner():
            raise ForbiddenError("Only admins and owners can remove members")

        member = await self.member_repo.get_by_id(member_id)
        if not member or member.organization_id != organization_id:
            raise NotFoundError("Member", member_id)

        # Cannot remove owner
        if member.role == Role.OWNER:
            raise ForbiddenError("Cannot remove organization owner")

        # Cannot remove yourself
        if member.id == current_member.id:
            raise ForbiddenError("Cannot remove yourself")

        await self.member_repo.delete(member)
