from sqlalchemy.ext.asyncio import AsyncSession

from app.core import AuthenticationError, ConflictError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_password_hash,
    verify_password,
)
from app.models.organization import Organization, OrganizationMember, Role
from app.models.user import User
from app.repositories.organization import OrganizationMemberRepository, OrganizationRepository
from app.repositories.user import UserRepository
from app.schemas.auth import TokenResponse, UserLogin, UserRegister


class AuthService:
    """Authentication service."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.user_repo = UserRepository(db)
        self.org_repo = OrganizationRepository(db)
        self.member_repo = OrganizationMemberRepository(db)

    async def register(self, data: UserRegister) -> tuple[User, Organization, TokenResponse]:
        """Register a new user with their first organization."""
        # Check if email already exists
        if await self.user_repo.email_exists(data.email):
            raise ConflictError("User with this email already exists")

        # Create user
        hashed_password = get_password_hash(data.password)
        user = await self.user_repo.create(
            email=data.email,
            hashed_password=hashed_password,
            name=data.name,
        )

        # Create organization
        organization = await self.org_repo.create(name=data.organization_name)

        # Add user as owner
        await self.member_repo.add_member(
            organization_id=organization.id,
            user_id=user.id,
            role=Role.OWNER,
        )

        # Generate tokens
        tokens = TokenResponse(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
        )

        return user, organization, tokens

    async def login(self, data: UserLogin) -> TokenResponse:
        """Authenticate user and return tokens."""
        user = await self.user_repo.get_by_email(data.email)

        if not user or not verify_password(data.password, user.hashed_password):
            raise AuthenticationError("Invalid email or password")

        return TokenResponse(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
        )

    async def refresh_tokens(self, refresh_token: str) -> TokenResponse:
        """Refresh access token using refresh token."""
        payload = decode_token(refresh_token)

        if not payload or payload.get("type") != "refresh":
            raise AuthenticationError("Invalid refresh token")

        user_id = int(payload.get("sub", 0))
        user = await self.user_repo.get_by_id(user_id)

        if not user:
            raise AuthenticationError("User not found")

        return TokenResponse(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
        )
