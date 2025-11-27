"""FastAPI application entry point."""
import logging
from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError as PydanticValidationError

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import AppException

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan handler."""
    logger.info("Starting Mini CRM API...")
    yield
    logger.info("Shutting down Mini CRM API...")


app = FastAPI(
    title="Mini CRM API",
    description="""
## Multi-tenant mini-CRM backend service

### Features
- **Organizations**: Multi-tenant support with role-based access control
- **Contacts**: Customer contact management
- **Deals**: Sales pipeline with stages and statuses
- **Tasks**: Task management linked to deals
- **Activities**: Timeline of events and comments
- **Analytics**: Sales funnel and deal summaries

### Authentication
All endpoints (except /health and /auth/*) require JWT authentication.
Include the token in the Authorization header: `Bearer <token>`

### Organization Context
Most endpoints require an organization context via the `X-Organization-Id` header.

### Roles
- **owner**: Full access, can manage organization settings and members
- **admin**: Full access, can manage organization settings and members
- **manager**: Can manage all resources except organization settings
- **member**: Can view all, but only modify own contacts, deals, and tasks
    """,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    openapi_tags=[
        {"name": "auth", "description": "Authentication and registration"},
        {"name": "organizations", "description": "Organization and member management"},
        {"name": "contacts", "description": "Contact management"},
        {"name": "deals", "description": "Deal management"},
        {"name": "tasks", "description": "Task management"},
        {"name": "activities", "description": "Activity timeline"},
        {"name": "analytics", "description": "Analytics and reports"},
    ],
)


# ============== Exception Handlers ==============

@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """Handle application-specific exceptions."""
    logger.warning(
        f"AppException: {exc.code} - {exc.message}",
        extra={"path": request.url.path, "details": exc.details},
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
            }
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Handle Pydantic validation errors from request parsing."""
    errors: list[dict[str, Any]] = []
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error["loc"][1:])  # Skip 'body'
        errors.append({
            "field": field or "request",
            "message": error["msg"],
            "type": error["type"],
        })
    
    logger.warning(
        f"Validation error on {request.url.path}",
        extra={"errors": errors},
    )
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Request validation failed",
                "details": {"errors": errors},
            }
        },
    )


@app.exception_handler(PydanticValidationError)
async def pydantic_validation_handler(
    request: Request, exc: PydanticValidationError
) -> JSONResponse:
    """Handle Pydantic validation errors from model validation."""
    errors: list[dict[str, Any]] = []
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error["loc"])
        errors.append({
            "field": field,
            "message": error["msg"],
            "type": error["type"],
        })
    
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Data validation failed",
                "details": {"errors": errors},
            }
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle unexpected exceptions."""
    logger.exception(f"Unhandled exception on {request.url.path}: {exc}")
    
    # In debug mode, include exception details
    details: dict[str, Any] = {}
    if settings.debug:
        details["exception_type"] = type(exc).__name__
        details["exception_message"] = str(exc)
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred",
                "details": details,
            }
        },
    )


# ============== Routers ==============

app.include_router(api_router, prefix=settings.api_v1_prefix)


# ============== Health Check ==============

@app.get("/health", tags=["health"])
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/", include_in_schema=False)
async def root() -> dict[str, str]:
    """Root endpoint - redirect info."""
    return {
        "message": "Mini CRM API",
        "docs": "/docs" if settings.debug else "Disabled in production",
        "health": "/health",
    }
