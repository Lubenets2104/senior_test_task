from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import AuthenticationError, ForbiddenError, get_db
from app.core.security import decode_token
from app.models.organization import OrganizationMember, Role
from app.models.user import User
from app.repositories.organization import OrganizationMemberRepository
from app.repositories.user import UserRepository

DBSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(
    db: DBSession,
    authorization: Annotated[str | None, Header()] = None,
) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise AuthenticationError("Missing or invalid authorization header")

    token = authorization.split(" ")[1]
    payload = decode_token(token)

    if not payload or payload.get("type") != "access":
        raise AuthenticationError("Invalid or expired token")

    user_id = int(payload.get("sub", 0))
    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(user_id)

    if not user:
        raise AuthenticationError("User not found")

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_organization_context(
    db: DBSession,
    current_user: CurrentUser,
    x_organization_id: Annotated[int | None, Header()] = None,
) -> OrganizationMember:
    if not x_organization_id:
        raise ForbiddenError("X-Organization-Id header is required")

    member_repo = OrganizationMemberRepository(db)
    member = await member_repo.get_membership(current_user.id, x_organization_id)

    if not member:
        raise ForbiddenError("You are not a member of this organization")

    return member


OrgContext = Annotated[OrganizationMember, Depends(get_organization_context)]


def require_roles(*allowed_roles: Role):
    async def role_checker(org_context: OrgContext) -> OrganizationMember:
        if org_context.role not in allowed_roles:
            raise ForbiddenError(
                f"This action requires one of the following roles: {', '.join(r.value for r in allowed_roles)}"
            )
        return org_context

    return role_checker


RequireAdmin = Annotated[OrganizationMember, Depends(require_roles(Role.OWNER, Role.ADMIN))]
RequireManager = Annotated[
    OrganizationMember, Depends(require_roles(Role.OWNER, Role.ADMIN, Role.MANAGER))
]
