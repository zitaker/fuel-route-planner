"""Import of fuel prices: CSV parsing, deduplication and station coordinates."""

import csv
import logging
from collections.abc import Callable
from pathlib import Path

from django.db import transaction
from pydantic import ValidationError

from src.apps.fuel.dto import Coordinates, FuelStationData, ImportReport
from src.apps.fuel.exceptions import FuelImportError
from src.apps.fuel.geonames import load_coordinates
from src.apps.fuel.models import CityLocation, FuelStation
from src.apps.fuel.normalize import city_key
from src.apps.fuel.schemas import FuelPriceRow
from src.contrib.geocoding.constants import ORS_SOURCE
from src.contrib.geocoding.services import geocode_city
from src.contrib.ors.exceptions import OrsException

logger = logging.getLogger(__name__)

US_STATES = frozenset(
    {
        "AL",
        "AK",
        "AZ",
        "AR",
        "CA",
        "CO",
        "CT",
        "DE",
        "FL",
        "GA",
        "HI",
        "ID",
        "IL",
        "IN",
        "IA",
        "KS",
        "KY",
        "LA",
        "ME",
        "MD",
        "MA",
        "MI",
        "MN",
        "MS",
        "MO",
        "MT",
        "NE",
        "NV",
        "NH",
        "NJ",
        "NM",
        "NY",
        "NC",
        "ND",
        "OH",
        "OK",
        "OR",
        "PA",
        "RI",
        "SC",
        "SD",
        "TN",
        "TX",
        "UT",
        "VT",
        "VA",
        "WA",
        "WV",
        "WI",
        "WY",
        "DC",
    }
)

Geocoder = Callable[[str, str], Coordinates | None]


def parse_csv(path: Path) -> tuple[list[FuelStationData], int, int, int]:
    """Read the CSV, validate rows and keep one cheapest row per station.

    Args:
        path: Path of the fuel prices CSV.

    Returns:
        Tuple of (stations, rows read, invalid rows, rows outside the USA).

    Raises:
        FuelImportError: If the file does not exist.

    """
    if not path.is_file():
        raise FuelImportError(f"CSV file not found: {path}")

    cheapest: dict[int, FuelStationData] = {}
    rows_read = invalid = non_us = 0
    with path.open(newline="", encoding="utf-8") as file:
        for number, raw in enumerate(csv.DictReader(file), start=2):
            rows_read += 1
            try:
                row = FuelPriceRow.model_validate(raw)
            except ValidationError as exc:
                invalid += 1
                logger.warning(
                    "Skipping CSV line %d: %s", number, exc.errors()[0]["msg"]
                )
                continue
            if row.state not in US_STATES:
                non_us += 1
                continue
            station = FuelStationData(
                opis_id=row.opis_id,
                name=row.name,
                address=row.address,
                city=row.city,
                state=row.state,
                price=row.price,
            )
            known = cheapest.get(station.opis_id)
            if known is None or station.price < known.price:
                cheapest[station.opis_id] = station
    return list(cheapest.values()), rows_read, invalid, non_us


def ors_geocoder(city: str, state: str) -> Coordinates | None:
    """Geocode a city with OpenRouteService; return None on any service failure."""
    try:
        point = geocode_city(city, state)
    except OrsException as exc:
        logger.warning("Geocoding of %s, %s failed: %s", city, state, exc)
        return None
    if point is None:
        return None
    return Coordinates(lat=point.lat, lon=point.lon, source=ORS_SOURCE)


def resolve_locations(
    pairs: dict[tuple[str, str], str],
    geonames_path: Path | None,
    geocoder: Geocoder | None,
) -> tuple[dict[tuple[str, str], Coordinates], dict[str, int]]:
    """Find coordinates for (city key, state) pairs and cache them in the DB.

    Order of sources: already cached rows, the GeoNames dump, the geocoder.

    Args:
        pairs: Mapping of (city key, state) to a display city name.
        geonames_path: GeoNames dump, or None to skip it.
        geocoder: Fallback geocoding function, or None to skip it.

    Returns:
        Coordinates by pair and counters per source.

    """
    found: dict[tuple[str, str], Coordinates] = {
        (loc.city_key, loc.state): Coordinates(loc.lat, loc.lon, loc.source)
        for loc in CityLocation.objects.all()
    }
    counters = {"cached": len(found.keys() & pairs.keys()), "geonames": 0, "ors": 0}

    missing = pairs.keys() - found.keys()
    new: dict[tuple[str, str], Coordinates] = {}
    if missing and geonames_path is not None:
        new.update(load_coordinates(geonames_path, missing))
        counters["geonames"] = len(new)
    if geocoder is not None:
        for key in sorted(missing - new.keys()):
            point = geocoder(pairs[key], key[1])
            if point is not None:
                new[key] = point
                counters["ors"] += 1

    CityLocation.objects.bulk_create(
        [
            CityLocation(
                city_key=key[0], state=key[1], lat=c.lat, lon=c.lon, source=c.source
            )
            for key, c in new.items()
        ]
    )
    found.update(new)
    return found, counters


@transaction.atomic
def import_fuel_prices(
    csv_path: Path,
    geonames_path: Path | None,
    geocoder: Geocoder | None = ors_geocoder,
) -> ImportReport:
    """Import stations from the CSV; safe to run repeatedly.

    Args:
        csv_path: Fuel prices CSV.
        geonames_path: GeoNames dump with coordinates, or None.
        geocoder: Fallback for cities missing in GeoNames, or None.

    Returns:
        Report with counters of the run.

    Raises:
        FuelImportError: If the CSV file does not exist.
        GeonamesFileError: If the GeoNames file is unusable.

    """
    stations, rows_read, invalid, non_us = parse_csv(csv_path)
    pairs = {(city_key(s.city), s.state): s.city for s in stations}
    locations, counters = resolve_locations(pairs, geonames_path, geocoder)

    objects: list[FuelStation] = []
    without_location = 0
    for station in stations:
        point = locations.get((city_key(station.city), station.state))
        if point is None:
            without_location += 1
            logger.warning(
                "No coordinates for station %d (%s, %s)",
                station.opis_id,
                station.city,
                station.state,
            )
            continue
        objects.append(
            FuelStation(
                opis_id=station.opis_id,
                name=station.name,
                address=station.address,
                city=station.city,
                state=station.state,
                price=station.price,
                lat=point.lat,
                lon=point.lon,
            )
        )
    FuelStation.objects.bulk_create(
        objects,
        update_conflicts=True,
        unique_fields=["opis_id"],
        update_fields=["name", "address", "city", "state", "price", "lat", "lon"],
    )
    FuelStation.objects.exclude(opis_id__in=[o.opis_id for o in objects]).delete()
    report = ImportReport(
        rows_read=rows_read,
        invalid_rows=invalid,
        non_us_rows=non_us,
        stations_imported=len(objects),
        stations_without_location=without_location,
        cities_from_geonames=counters["geonames"],
        cities_from_geocoder=counters["ors"],
        cities_cached=counters["cached"],
    )
    logger.info("Fuel import finished: %s", report)
    return report
