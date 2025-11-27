from fastapi import APIRouter, status

from app.api.v1.dependencies import DBSession
from app.schemas.auth import RefreshTokenRequest, TokenResponse, UserLogin, UserRegister
from app.schemas.organization import OrganizationResponse
from app.schemas.user import UserResponse
from app.services.auth import AuthService

router = APIRouter()


@router.post(
    "/register",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Register new user with organization",
)
async def register(
    data: UserRegister,
    db: DBSession,
) -> dict:
    """
    Register a new user and create their first organization.
    The user will be the owner of the organization.
    """
    service = AuthService(db)
    user, organization, tokens = await service.register(data)

    return {
        "user": UserResponse.model_validate(user),
        "organization": OrganizationResponse.model_validate(organization),
        "tokens": tokens,
    }


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login user",
)
async def login(
    data: UserLogin,
    db: DBSession,
) -> TokenResponse:
    """
    Authenticate user and return access/refresh tokens.
    """
    service = AuthService(db)
    return await service.login(data)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh access token",
)
async def refresh_tokens(
    data: RefreshTokenRequest,
    db: DBSession,
) -> TokenResponse:
    """
    Get new access and refresh tokens using a valid refresh token.
    """
    service = AuthService(db)
    return await service.refresh_tokens(data.refresh_token)
