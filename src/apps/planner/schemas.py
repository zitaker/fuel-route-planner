"""Pydantic schemas of the route planning API."""

from typing import Literal

from pydantic import BaseModel, Field

from src.contrib.routing.schemas import PointIn


class RouteRequest(BaseModel):
    """Request body: start and finish coordinates (inside the USA)."""

    start: PointIn
    finish: PointIn


class LineStringOut(BaseModel):
    """GeoJSON LineString; coordinates are ``[lon, lat]`` pairs."""

    type: Literal["LineString"] = "LineString"
    coordinates: list[tuple[float, float]]


class RouteOut(BaseModel):
    """Route summary with simplified geometry."""

    distance_miles: float
    duration_hours: float
    geometry: LineStringOut


class FuelStopOut(BaseModel):
    """A fuel purchase."""

    station_id: int
    name: str
    address: str
    city: str
    state: str
    lat: float
    lon: float
    route_mile: float = Field(description="Distance from the start along the route")
    price_per_gallon: float
    gallons: float
    cost: float


class AssumptionsOut(BaseModel):
    """Vehicle assumptions behind the calculation."""

    range_miles: float
    miles_per_gallon: float
    initial_tank: Literal["full"] = "full"
    corridor_miles: float


class RouteResponse(BaseModel):
    """Planned route with fuel stops and total fuel cost."""

    start: PointIn
    finish: PointIn
    route: RouteOut
    fuel_stops: list[FuelStopOut]
    total_gallons_purchased: float
    total_cost: float = Field(description="Total cost in USD of the purchased fuel")
    currency: Literal["USD"] = "USD"
    assumptions: AssumptionsOut
    map_url: str
