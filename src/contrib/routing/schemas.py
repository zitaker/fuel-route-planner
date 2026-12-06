"""Pydantic schemas of the OpenRouteService directions response and our points."""

from pydantic import BaseModel, Field


class PointIn(BaseModel):
    """Geographic point as received from API clients."""

    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


class LineGeometry(BaseModel):
    """GeoJSON line; coordinates are ``[lon, lat]`` pairs."""

    coordinates: list[tuple[float, float]] = Field(min_length=2)


class Summary(BaseModel):
    """Total distance (meters) and duration (seconds) of the route."""

    distance: float = Field(ge=0)
    duration: float = Field(ge=0)


class FeatureProperties(BaseModel):
    """Properties of the route feature that the project reads."""

    summary: Summary


class RouteFeature(BaseModel):
    """The route feature of the directions response."""

    geometry: LineGeometry
    properties: FeatureProperties


class DirectionsResponse(BaseModel):
    """GeoJSON directions response: a single route feature."""

    features: list[RouteFeature] = Field(min_length=1)
