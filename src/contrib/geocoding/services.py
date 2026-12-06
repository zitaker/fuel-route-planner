"""Geocode a US city to coordinates through OpenRouteService."""

import logging
from dataclasses import dataclass

from pydantic import ValidationError

from src.contrib.geocoding.schemas import GeocodeResponse
from src.contrib.ors.client import call_ors, geocode
from src.contrib.ors.exceptions import OrsInvalidResponseError

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class GeocodedPoint:
    """Coordinates of a geocoded place."""

    lat: float
    lon: float
    label: str


def geocode_city(city: str, state: str) -> GeocodedPoint | None:
    """Find coordinates of a US city with one OpenRouteService call.

    Args:
        city: City name.
        state: Two-letter US state code.

    Returns:
        The point, or None when nothing matches the city inside the state.

    Raises:
        OrsApiError: If the service call fails.
        OrsInvalidResponseError: If the response has an unexpected shape.

    """
    raw = call_ors(
        "geocode",
        geocode.pelias_search,
        text=f"{city}, {state}, USA",
        country="USA",
        size=1,
    )
    try:
        response = GeocodeResponse.model_validate(raw)
    except ValidationError as exc:
        raise OrsInvalidResponseError("Unexpected geocoding response") from exc

    for feature in response.features:
        if feature.properties.region_a == state:
            lon, lat = feature.geometry.coordinates
            return GeocodedPoint(lat=lat, lon=lon, label=feature.properties.label)
    logger.warning("Geocoder found nothing for %s, %s", city, state)
    return None
