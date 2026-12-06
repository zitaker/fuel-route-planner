"""Internal data structures of the fuel app."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class FuelStationData:
    """Fuel station parsed from the CSV, before coordinates are attached."""

    opis_id: int
    name: str
    address: str
    city: str
    state: str
    price: Decimal


@dataclass(frozen=True, slots=True)
class Coordinates:
    """Geographic coordinates in degrees."""

    lat: float
    lon: float
    source: str


@dataclass(frozen=True, slots=True)
class ImportReport:
    """Summary of a fuel prices import run."""

    rows_read: int
    invalid_rows: int
    non_us_rows: int
    stations_imported: int
    stations_without_location: int
    cities_from_geonames: int
    cities_from_geocoder: int
    cities_cached: int
