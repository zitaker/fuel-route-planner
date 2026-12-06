"""Pydantic schemas of the OpenRouteService (Pelias) geocoding response."""

from pydantic import BaseModel, Field


class PointGeometry(BaseModel):
    """GeoJSON point; coordinates are ``[lon, lat]``."""

    coordinates: tuple[float, float]


class GeocodeProperties(BaseModel):
    """Properties of a geocoding result that the project needs."""

    label: str
    region_a: str | None = None


class GeocodeFeature(BaseModel):
    """Single geocoding result."""

    geometry: PointGeometry
    properties: GeocodeProperties


class GeocodeResponse(BaseModel):
    """Geocoding response: only the features are used."""

    features: list[GeocodeFeature] = Field(default_factory=list)
