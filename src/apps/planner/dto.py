"""Internal data structures of the planner app."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class Station:
    """Fuel station candidate."""

    opis_id: int
    name: str
    address: str
    city: str
    state: str
    lat: float
    lon: float
    price: float


@dataclass(frozen=True, slots=True)
class RouteStation:
    """A station near the route and its position along it."""

    station: Station
    route_mile: float


@dataclass(frozen=True, slots=True)
class FuelStop:
    """A purchase of fuel at a station."""

    station: Station
    route_mile: float
    gallons: Decimal
    price: Decimal
    cost: Decimal


@dataclass(frozen=True, slots=True)
class FuelPlan:
    """Result of the optimization."""

    stops: tuple[FuelStop, ...]
    total_cost: Decimal
    total_gallons: Decimal
    distance_miles: float
