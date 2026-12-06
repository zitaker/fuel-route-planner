"""Internal data structures of the routing module."""

from dataclasses import dataclass

METERS_IN_MILE = 1609.344


@dataclass(frozen=True, slots=True)
class Point:
    """A geographic point in degrees."""

    lat: float
    lon: float


@dataclass(frozen=True, slots=True)
class Route:
    """Driving route; geometry is a sequence of ``(lon, lat)`` pairs."""

    coordinates: tuple[tuple[float, float], ...]
    distance_m: float
    duration_s: float

    @property
    def distance_miles(self) -> float:
        """Route length in miles."""
        return self.distance_m / METERS_IN_MILE
