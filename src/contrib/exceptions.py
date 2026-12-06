"""Base exceptions shared by all project modules."""

from enum import StrEnum


class ErrorCode(StrEnum):
    """Machine-readable error codes returned by the API."""

    VALIDATION_ERROR = "validation_error"
    NOT_FOUND = "not_found"
    INTERNAL_ERROR = "internal_error"


class FuelRouteException(Exception):
    """Base exception for all errors raised by the project."""

    status_code: int = 500
    default_code: str = ErrorCode.INTERNAL_ERROR

    def __init__(self, message: str, code: str | None = None) -> None:
        self.message = message
        self.code = code or self.default_code

        super().__init__(str(self))

    def __str__(self) -> str:
        """Return the error as ``code: message``."""
        return f"{self.code}: {self.message}"


class ProjectValidationError(FuelRouteException):
    """Raised when input data does not satisfy business rules."""

    status_code = 422
    default_code = ErrorCode.VALIDATION_ERROR


class ProjectNotFoundError(FuelRouteException):
    """Raised when a requested object does not exist."""

    status_code = 404
    default_code = ErrorCode.NOT_FOUND
