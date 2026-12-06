"""Exceptions of the OpenRouteService wrapper."""

from enum import StrEnum

from src.contrib.exceptions import FuelRouteException


class OrsErrorCode(StrEnum):
    """Error codes of the OpenRouteService wrapper."""

    NOT_CONFIGURED = "ors_not_configured"
    API_ERROR = "ors_api_error"
    TIMEOUT = "ors_timeout"
    QUOTA_EXCEEDED = "ors_quota_exceeded"
    INVALID_RESPONSE = "ors_invalid_response"


class OrsException(FuelRouteException):
    """Base exception for OpenRouteService wrapper errors."""

    status_code = 502
    default_code = OrsErrorCode.API_ERROR


class OrsConfigurationError(OrsException):
    """Raised when the OpenRouteService API key is not configured."""

    status_code = 500
    default_code = OrsErrorCode.NOT_CONFIGURED


class OrsApiError(OrsException):
    """Raised when OpenRouteService rejects a request or fails."""


class OrsTimeoutError(OrsException):
    """Raised when an OpenRouteService request times out."""

    status_code = 504
    default_code = OrsErrorCode.TIMEOUT


class OrsQuotaError(OrsException):
    """Raised when the OpenRouteService quota is exhausted."""

    status_code = 429
    default_code = OrsErrorCode.QUOTA_EXCEEDED


class OrsInvalidResponseError(OrsException):
    """Raised when OpenRouteService returns data of an unexpected shape."""

    default_code = OrsErrorCode.INVALID_RESPONSE
