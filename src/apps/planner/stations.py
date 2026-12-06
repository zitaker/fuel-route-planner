"""Process-wide index of fuel stations used for corridor searches."""

import logging
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from src.apps.fuel.models import FuelStation
from src.apps.planner.dto import Station
from src.apps.planner.exceptions import StationsNotImportedError
from src.apps.planner.geo import to_unit_vectors

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class StationIndex:
    """All stations with their positions as unit vectors for fast lookups."""

    stations: tuple[Station, ...]
    vectors: NDArray[np.float64]


_index: StationIndex | None = None


def get_station_index() -> StationIndex:
    """Return the station index, loading it from the database once per process.

    Returns:
        The index of every imported station.

    Raises:
        StationsNotImportedError: If the database has no stations.

    """
    global _index
    if _index is None:
        stations = tuple(
            Station(
                opis_id=row.opis_id,
                name=row.name,
                address=row.address,
                city=row.city,
                state=row.state,
                lat=row.lat,
                lon=row.lon,
                price=float(row.price),
            )
            for row in FuelStation.objects.all()
        )
        if not stations:
            raise StationsNotImportedError(
                "No fuel stations in the database; run import_fuel_prices"
            )
        vectors = to_unit_vectors(
            np.array([s.lat for s in stations]), np.array([s.lon for s in stations])
        )
        _index = StationIndex(stations=stations, vectors=vectors)
        logger.info("Station index loaded: %d stations", len(stations))
    return _index


def reset_station_index() -> None:
    """Forget the loaded index (after an import, and in tests)."""
    global _index
    _index = None
