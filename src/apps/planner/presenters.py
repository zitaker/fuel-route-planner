"""Convert planning results to API responses and cache them for the map."""

import hashlib
import logging

from django.conf import settings
from django.core.cache import cache
from django.http import HttpRequest
from django.urls import reverse
from shapely.geometry import LineString

from src.apps.planner.schemas import (
    AssumptionsOut,
    FuelStopOut,
    LineStringOut,
    RouteOut,
    RouteResponse,
)
from src.apps.planner.services import RoutePlan, plan_route
from src.contrib.routing.dto import Point
from src.contrib.routing.schemas import PointIn
from src.contrib.routing.services import cache_key

logger = logging.getLogger(__name__)

RESULT_KEY_PREFIX = "route-result"
SECONDS_IN_HOUR = 3600


def result_id(start: Point, finish: Point) -> str:
    """Return a short stable identifier of a route request."""
    return hashlib.sha256(cache_key(start, finish).encode()).hexdigest()[:16]


def simplify(coordinates: tuple[tuple[float, float], ...]) -> list[tuple[float, float]]:
    """Reduce the number of geometry points (Douglas-Peucker via shapely)."""
    line = LineString(coordinates).simplify(
        settings.ROUTE_SIMPLIFY_TOLERANCE_DEG, preserve_topology=False
    )
    return [(x, y) for x, y in line.coords]


def build_response(
    start: Point, finish: Point, plan: RoutePlan, map_url: str
) -> RouteResponse:
    """Build the API response from a plan.

    Args:
        start: Requested start point.
        finish: Requested finish point.
        plan: Route with its fuel plan.
        map_url: Absolute URL of the HTML map of this result.

    Returns:
        The response model.

    """
    fuel = plan.fuel
    return RouteResponse(
        start=PointIn(lat=start.lat, lon=start.lon),
        finish=PointIn(lat=finish.lat, lon=finish.lon),
        route=RouteOut(
            distance_miles=round(plan.route.distance_miles, 1),
            duration_hours=round(plan.route.duration_s / SECONDS_IN_HOUR, 2),
            geometry=LineStringOut(coordinates=simplify(plan.route.coordinates)),
        ),
        fuel_stops=[
            FuelStopOut(
                station_id=stop.station.opis_id,
                name=stop.station.name,
                address=stop.station.address,
                city=stop.station.city,
                state=stop.station.state,
                lat=stop.station.lat,
                lon=stop.station.lon,
                route_mile=round(stop.route_mile, 1),
                price_per_gallon=float(stop.price),
                gallons=float(stop.gallons),
                cost=float(stop.cost),
            )
            for stop in fuel.stops
        ],
        total_gallons_purchased=float(fuel.total_gallons),
        total_cost=float(fuel.total_cost),
        assumptions=AssumptionsOut(
            range_miles=settings.VEHICLE_RANGE_MILES,
            miles_per_gallon=settings.VEHICLE_MPG,
            corridor_miles=settings.FUEL_CORRIDOR_MILES,
        ),
        map_url=map_url,
    )


def calculate_route(request: HttpRequest, start: Point, finish: Point) -> RouteResponse:
    """Plan a route, build the response and cache it for the map page.

    Args:
        request: Current request, used to build the absolute map URL.
        start: Start point.
        finish: Finish point.

    Returns:
        The response model with a link to the map.

    Raises:
        FuelRouteException: If the route cannot be planned.

    """
    plan = plan_route(start, finish)
    identifier = result_id(start, finish)
    map_url = request.build_absolute_uri(
        reverse("api-1.0.0:route_map", kwargs={"result_id": identifier})
    )
    response = build_response(start, finish, plan, map_url)
    store_result(identifier, response)
    return response


def store_result(identifier: str, response: RouteResponse) -> None:
    """Cache a response so that the map page can be built without API calls."""
    cache.set(
        f"{RESULT_KEY_PREFIX}:{identifier}",
        response.model_dump_json(),
        settings.ROUTE_CACHE_TTL,
    )


def load_result(identifier: str) -> RouteResponse | None:
    """Return a cached response, or None when it is unknown or expired."""
    raw: str | None = cache.get(f"{RESULT_KEY_PREFIX}:{identifier}")
    if raw is None:
        logger.info("Route result cache miss: %s", identifier)
        return None
    return RouteResponse.model_validate_json(raw)
