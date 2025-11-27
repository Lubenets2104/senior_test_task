from fastapi import APIRouter, status

from app.api.v1.dependencies import CurrentUser, DBSession, OrgContext, RequireAdmin
from app.schemas.organization import (
    OrganizationCreate,
    OrganizationMemberCreate,
    OrganizationMemberResponse,
    OrganizationMemberUpdate,
    OrganizationResponse,
)
from app.services.organization import OrganizationService

router = APIRouter()


@router.get(
    "/me",
    response_model=list[OrganizationMemberResponse],
    summary="Get user's organizations",
)
async def get_my_organizations(
    current_user: CurrentUser,
    db: DBSession,
) -> list[OrganizationMemberResponse]:
    """
    Get all organizations the current user is a member of.
    """
    service = OrganizationService(db)
    memberships = await service.get_user_organizations(current_user.id)

    result = []
    for m in memberships:
        resp = OrganizationMemberResponse(
            id=m.id,
            organization_id=m.organization_id,
            user_id=m.user_id,
            role=m.role,
            created_at=m.created_at,
            organization_name=m.organization.name if m.organization else None,
        )
        result.append(resp)

    return result


@router.post(
    "",
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create organization",
)
async def create_organization(
    data: OrganizationCreate,
    current_user: CurrentUser,
    db: DBSession,
) -> OrganizationResponse:
    """
    Create a new organization. The current user becomes the owner.
    """
    service = OrganizationService(db)
    organization, _ = await service.create_organization(current_user.id, data)
    return OrganizationResponse.model_validate(organization)


@router.get(
    "/{org_id}/members",
    response_model=list[OrganizationMemberResponse],
    summary="Get organization members",
)
async def get_organization_members(
    org_id: int,
    org_context: OrgContext,
    db: DBSession,
) -> list[OrganizationMemberResponse]:
    """
    Get all members of the organization.
    """
    service = OrganizationService(db)
    members = await service.get_organization_members(org_id)

    result = []
    for m in members:
        resp = OrganizationMemberResponse(
            id=m.id,
            organization_id=m.organization_id,
            user_id=m.user_id,
            role=m.role,
            created_at=m.created_at,
            user_name=m.user.name if m.user else None,
            user_email=m.user.email if m.user else None,
        )
        result.append(resp)

    return result


@router.post(
    "/{org_id}/members",
    response_model=OrganizationMemberResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add member to organization",
)
async def add_organization_member(
    org_id: int,
    data: OrganizationMemberCreate,
    org_context: RequireAdmin,
    db: DBSession,
) -> OrganizationMemberResponse:
    """
    Add a new member to the organization.
    Only admins and owners can add members.
    """
    service = OrganizationService(db)
    member = await service.add_member(org_id, data, org_context)
    return OrganizationMemberResponse.model_validate(member)


@router.patch(
    "/{org_id}/members/{member_id}",
    response_model=OrganizationMemberResponse,
    summary="Update member role",
)
async def update_organization_member(
    org_id: int,
    member_id: int,
    data: OrganizationMemberUpdate,
    org_context: RequireAdmin,
    db: DBSession,
) -> OrganizationMemberResponse:
    """
    Update a member's role in the organization.
    Only admins and owners can change roles.
    """
    service = OrganizationService(db)
    member = await service.update_member_role(org_id, member_id, data, org_context)
    return OrganizationMemberResponse.model_validate(member)


@router.delete(
    "/{org_id}/members/{member_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove member from organization",
)
async def remove_organization_member(
    org_id: int,
    member_id: int,
    org_context: RequireAdmin,
    db: DBSession,
) -> None:
    """
    Remove a member from the organization.
    Only admins and owners can remove members.
    Cannot remove the organization owner.
    """
    service = OrganizationService(db)
    await service.remove_member(org_id, member_id, org_context)
