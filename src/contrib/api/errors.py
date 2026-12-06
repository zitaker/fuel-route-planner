"""Unified JSON error format and exception handlers for the API."""

import logging
from typing import Any

from django.http import HttpRequest, HttpResponse
from ninja import NinjaAPI
from ninja.errors import ValidationError as NinjaValidationError
from pydantic import BaseModel

from src.contrib.exceptions import ErrorCode, FuelRouteException

logger = logging.getLogger(__name__)


class ErrorBody(BaseModel):
    """Description of a single error."""

    code: str
    message: str
    details: list[dict[str, Any]] | None = None


class ErrorResponse(BaseModel):
    """Envelope of every error response of the API."""

    error: ErrorBody


def _error_response(
    api: NinjaAPI,
    request: HttpRequest,
    status: int,
    body: ErrorBody,
) -> HttpResponse:
    """Render an error envelope with the given HTTP status."""
    return api.create_response(
        request,
        ErrorResponse(error=body).model_dump(exclude_none=True),
        status=status,
    )


def register_exception_handlers(api: NinjaAPI) -> None:
    """Attach handlers producing the unified error format to the API.

    Args:
        api: Ninja API instance to configure.

    """

    @api.exception_handler(FuelRouteException)
    def handle_project_error(
        request: HttpRequest, exc: FuelRouteException
    ) -> HttpResponse:
        """Convert project exceptions to the error envelope."""
        if exc.status_code >= 500:
            logger.error("Project error: %s", exc)
        else:
            logger.warning("Project error: %s", exc)
        return _error_response(
            api,
            request,
            exc.status_code,
            ErrorBody(code=str(exc.code), message=exc.message),
        )

    @api.exception_handler(NinjaValidationError)
    def handle_validation_error(
        request: HttpRequest, exc: NinjaValidationError
    ) -> HttpResponse:
        """Convert request validation errors to the error envelope."""
        return _error_response(
            api,
            request,
            422,
            ErrorBody(
                code=ErrorCode.VALIDATION_ERROR,
                message="Request validation failed",
                details=[dict(error) for error in exc.errors],
            ),
        )

    @api.exception_handler(Exception)
    def handle_unexpected_error(request: HttpRequest, exc: Exception) -> HttpResponse:
        """Log an unexpected exception and hide its details from the client."""
        logger.exception("Unhandled exception: %s", exc)
        return _error_response(
            api,
            request,
            500,
            ErrorBody(code=ErrorCode.INTERNAL_ERROR, message="Internal server error"),
        )
