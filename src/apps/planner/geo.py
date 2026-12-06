"""Geometry helpers: distances on the sphere in miles."""

import numpy as np
from numpy.typing import NDArray

EARTH_RADIUS_MILES = 3958.7613


def to_unit_vectors(
    lat: NDArray[np.float64], lon: NDArray[np.float64]
) -> NDArray[np.float64]:
    """Convert degrees to 3D unit vectors (shape ``(n, 3)``)."""
    lat_r, lon_r = np.radians(lat), np.radians(lon)
    return np.column_stack(
        (np.cos(lat_r) * np.cos(lon_r), np.cos(lat_r) * np.sin(lon_r), np.sin(lat_r))
    )


def miles_to_chord(miles: float) -> float:
    """Convert a great-circle distance to a chord length on the unit sphere."""
    return float(2 * np.sin(miles / (2 * EARTH_RADIUS_MILES)))


def cumulative_miles(
    lat: NDArray[np.float64], lon: NDArray[np.float64]
) -> NDArray[np.float64]:
    """Return the along-line distance (miles) from the first point to each point."""
    lat_r, lon_r = np.radians(lat), np.radians(lon)
    d_lat = np.diff(lat_r)
    d_lon = np.diff(lon_r)
    a = np.sin(d_lat / 2) ** 2 + np.cos(lat_r[:-1]) * np.cos(lat_r[1:]) * (
        np.sin(d_lon / 2) ** 2
    )
    segments = 2 * EARTH_RADIUS_MILES * np.arcsin(np.sqrt(a))
    return np.concatenate(([0.0], np.cumsum(segments)))
