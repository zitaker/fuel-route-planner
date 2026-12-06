"""Exceptions of the routing module."""

from enum import StrEnum

from src.contrib.exceptions import FuelRouteException


class RoutingErrorCode(StrEnum):
    """Error codes of the routing module."""

    OUTSIDE_USA = "point_outside_usa"
    SAME_POINT = "start_equals_finish"


class RoutingException(FuelRouteException):
    """Base exception for routing errors."""

    status_code = 422


class PointOutsideUsaError(RoutingException):
    """Raised when a start or finish point is outside the USA."""

    default_code = RoutingErrorCode.OUTSIDE_USA


class SamePointError(RoutingException):
    """Raised when start and finish are (almost) the same point."""

    default_code = RoutingErrorCode.SAME_POINT
