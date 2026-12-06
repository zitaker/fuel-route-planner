"""One-call route fetching from OpenRouteService."""

import logging

from pydantic import ValidationError

from src.contrib.ors.client import call_ors, directions
from src.contrib.ors.exceptions import OrsInvalidResponseError
from src.contrib.routing.dto import Point, Route
from src.contrib.routing.schemas import DirectionsResponse

logger = logging.getLogger(__name__)

PROFILE = "driving-car"


def fetch_route(start: Point, finish: Point) -> Route:
    """Request a driving route with a single directions call.

    Args:
        start: Start point.
        finish: Finish point.

    Returns:
        Route with full geometry, distance and duration.

    Raises:
        OrsApiError: If the service call fails.
        OrsQuotaError: If the quota is exhausted.
        OrsTimeoutError: If the request times out.
        OrsInvalidResponseError: If the response has an unexpected shape.

    """
    raw = call_ors(
        "directions",
        directions.directions,
        ((start.lon, start.lat), (finish.lon, finish.lat)),
        profile=PROFILE,
        format="geojson",
        instructions=False,
        # -1 removes the limit of snapping to the road network.
        radiuses=[-1, -1],
    )
    try:
        response = DirectionsResponse.model_validate(raw)
    except ValidationError as exc:
        raise OrsInvalidResponseError("Unexpected directions response") from exc

    feature = response.features[0]
    return Route(
        coordinates=tuple(feature.geometry.coordinates),
        distance_m=feature.properties.summary.distance,
        duration_s=feature.properties.summary.duration,
    )
