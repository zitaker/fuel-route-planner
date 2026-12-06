"""Route lookup with validation and caching."""

import logging

from django.conf import settings
from django.core.cache import cache

from src.contrib.routing.client import fetch_route
from src.contrib.routing.dto import Point, Route
from src.contrib.routing.exceptions import PointOutsideUsaError, SamePointError

logger = logging.getLogger(__name__)

# Bounding box of the contiguous USA (lat_min, lat_max, lon_min, lon_max).
USA_BBOX = (24.4, 49.5, -125.0, -66.9)
COORDINATE_DECIMALS = 4
CACHE_KEY_PREFIX = "route"


def validate_in_usa(point: Point, name: str) -> None:
    """Check that a point lies inside the contiguous USA bounding box.

    Args:
        point: Point to check.
        name: Point name used in the error message.

    Raises:
        PointOutsideUsaError: If the point is outside the box.

    """
    lat_min, lat_max, lon_min, lon_max = USA_BBOX
    if not (lat_min <= point.lat <= lat_max and lon_min <= point.lon <= lon_max):
        raise PointOutsideUsaError(f"The {name} point is outside the USA")


def _round(point: Point) -> Point:
    """Round a point so nearby requests share a cache entry (about 10 m)."""
    return Point(
        lat=round(point.lat, COORDINATE_DECIMALS),
        lon=round(point.lon, COORDINATE_DECIMALS),
    )


def cache_key(start: Point, finish: Point) -> str:
    """Build the cache key from rounded start and finish coordinates."""
    s, f = _round(start), _round(finish)
    return f"{CACHE_KEY_PREFIX}:{s.lat},{s.lon}:{f.lat},{f.lon}"


def get_route(start: Point, finish: Point) -> Route:
    """Return the driving route, calling the provider only on a cache miss.

    Args:
        start: Start point.
        finish: Finish point.

    Returns:
        The route.

    Raises:
        PointOutsideUsaError: If a point is outside the USA.
        SamePointError: If both points round to the same location.
        OrsException: If the provider call fails.

    """
    validate_in_usa(start, "start")
    validate_in_usa(finish, "finish")
    if _round(start) == _round(finish):
        raise SamePointError("Start and finish are the same point")

    key = cache_key(start, finish)
    cached: Route | None = cache.get(key)
    if cached is not None:
        logger.info("Route cache hit: %s", key)
        return cached

    logger.info("Route cache miss: %s", key)
    route = fetch_route(start, finish)
    cache.set(key, route, settings.ROUTE_CACHE_TTL)
    return route
