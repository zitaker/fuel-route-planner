"""Exceptions of the planner app."""

from enum import StrEnum

from src.contrib.exceptions import FuelRouteException


class PlannerErrorCode(StrEnum):
    """Error codes of the planner app."""

    ROUTE_UNREACHABLE = "route_unreachable"
    NO_STATIONS = "no_stations"


class PlannerException(FuelRouteException):
    """Base exception for fuel planning errors."""

    status_code = 422


class RouteUnreachableError(PlannerException):
    """Raised when the gap between fuel stations exceeds the vehicle range."""

    default_code = PlannerErrorCode.ROUTE_UNREACHABLE


class StationsNotImportedError(PlannerException):
    """Raised when there are no fuel stations in the database."""

    status_code = 503
    default_code = PlannerErrorCode.NO_STATIONS
