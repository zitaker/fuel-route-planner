"""Plan a route with cost-optimal fuel stops."""

import logging
import time
from dataclasses import dataclass

from django.conf import settings

from src.apps.planner.corridor import find_corridor_stations
from src.apps.planner.dto import FuelPlan
from src.apps.planner.optimizer import plan_fuel_stops
from src.apps.planner.stations import get_station_index
from src.contrib.routing.dto import Point, Route
from src.contrib.routing.services import get_route

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class RoutePlan:
    """A route together with its fuel plan."""

    route: Route
    fuel: FuelPlan


def plan_route(start: Point, finish: Point) -> RoutePlan:
    """Build the route and choose the cheapest fuel stops along it.

    Args:
        start: Start point.
        finish: Finish point.

    Returns:
        The route and the fuel plan.

    Raises:
        PointOutsideUsaError: If a point is outside the USA.
        OrsException: If the routing provider fails.
        StationsNotImportedError: If no stations were imported.
        RouteUnreachableError: If the route cannot be driven with the range.

    """
    route = get_route(start, finish)
    started = time.perf_counter()
    candidates = find_corridor_stations(
        route, get_station_index(), settings.FUEL_CORRIDOR_MILES
    )
    fuel = plan_fuel_stops(
        candidates,
        distance_miles=route.distance_miles,
        range_miles=settings.VEHICLE_RANGE_MILES,
        mpg=settings.VEHICLE_MPG,
    )
    logger.info(
        "Fuel plan: %d candidates, %d stops, cost %s in %.0f ms",
        len(candidates),
        len(fuel.stops),
        fuel.total_cost,
        (time.perf_counter() - started) * 1000,
    )
    return RoutePlan(route=route, fuel=fuel)
