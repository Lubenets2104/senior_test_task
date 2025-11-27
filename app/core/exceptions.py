"""Application exceptions with standardized error format."""
from typing import Any

from fastapi import HTTPException, status


class AppException(HTTPException):
    """Base application exception with structured error response."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ):
        self.code = code
        self.message = message
        self.details = details or {}
        super().__init__(
            status_code=status_code,
            detail={"code": code, "message": message, "details": details or {}},
        )


class ValidationError(AppException):
    """400 Bad Request - Validation errors."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="VALIDATION_ERROR",
            message=message,
            details=details,
        )


class AuthenticationError(AppException):
    """401 Unauthorized - Authentication failed."""

    def __init__(self, message: str = "Could not validate credentials"):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="AUTHENTICATION_ERROR",
            message=message,
        )


class ForbiddenError(AppException):
    """403 Forbidden - Access denied."""

    def __init__(self, message: str = "Access forbidden"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN",
            message=message,
        )


class NotFoundError(AppException):
    """404 Not Found - Resource not found."""

    def __init__(self, resource: str, identifier: str | int | None = None):
        message = f"{resource} not found"
        details: dict[str, Any] = {"resource": resource}
        if identifier:
            message = f"{resource} with id '{identifier}' not found"
            details["identifier"] = identifier
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND",
            message=message,
            details=details,
        )


class ConflictError(AppException):
    """409 Conflict - Resource conflict."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            code="CONFLICT",
            message=message,
            details=details,
        )


class BusinessRuleError(ValidationError):
    """Business rule violation error."""

    def __init__(self, rule: str, message: str, details: dict[str, Any] | None = None):
        error_details = {"rule": rule}
        if details:
            error_details.update(details)
        super().__init__(message=message, details=error_details)
        self.code = "BUSINESS_RULE_VIOLATION"


class RateLimitError(AppException):
    """429 Too Many Requests."""

    def __init__(self, message: str = "Too many requests", retry_after: int | None = None):
        details: dict[str, Any] = {}
        if retry_after:
            details["retry_after"] = retry_after
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="RATE_LIMIT_EXCEEDED",
            message=message,
            details=details,
        )


class InternalError(AppException):
    """500 Internal Server Error."""

    def __init__(self, message: str = "Internal server error"):
        super().__init__(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="INTERNAL_ERROR",
            message=message,
        )
