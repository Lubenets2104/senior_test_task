"""Core module - configuration, database, security, and exceptions."""
from app.core.config import settings
from app.core.database import Base, get_db
from app.core.exceptions import (
    AppException,
    AuthenticationError,
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    InternalError,
    NotFoundError,
    RateLimitError,
    ValidationError,
)

__all__ = [
    # Config
    "settings",
    # Database
    "Base",
    "get_db",
    # Exceptions
    "AppException",
    "AuthenticationError",
    "BusinessRuleError",
    "ConflictError",
    "ForbiddenError",
    "InternalError",
    "NotFoundError",
    "RateLimitError",
    "ValidationError",
]
