"""Shared pytest fixtures."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from django.core.cache import cache
from pytest_mock import MockerFixture

from src.apps.planner.stations import reset_station_index
from tests.factories import (
    CsvRowData,
    DirectionsResponseData,
    GeocodeResponseData,
    GeonamesRecordData,
    build_csv,
    build_geonames,
)


@pytest.fixture(autouse=True)
def _isolated_settings(settings: Any, tmp_path: Path) -> None:
    """Use a fake ORS key and an in-memory cache so no test touches the network."""
    settings.ORS_API_KEY = "test-key"
    settings.CACHES = {
        "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}
    }
    cache.clear()
    reset_station_index()


@pytest.fixture
def ors_geocode(mocker: MockerFixture) -> Any:
    """Patch the ORS geocoding call and return the mock.

    Set ``ors_geocode.return_value = GeocodeResponseData(...).to_payload()``.
    """
    mock = mocker.patch("src.contrib.geocoding.services.geocode.pelias_search")
    mock.return_value = GeocodeResponseData().to_payload()
    return mock


@pytest.fixture
def ors_directions(mocker: MockerFixture) -> Any:
    """Patch the ORS directions call and return the mock.

    Set ``ors_directions.return_value = DirectionsResponseData(...).to_payload()``.
    """
    mock = mocker.patch("src.contrib.routing.client.directions.directions")
    mock.return_value = DirectionsResponseData().to_payload()
    return mock


@pytest.fixture
def csv_file(tmp_path: Path) -> Callable[[list[CsvRowData]], Path]:
    """Return a factory writing a fuel prices CSV into a temp directory."""

    def make(rows: list[CsvRowData]) -> Path:
        path = tmp_path / "prices.csv"
        path.write_text(build_csv(rows), encoding="utf-8")
        return path

    return make


@pytest.fixture
def geonames_file(tmp_path: Path) -> Callable[[list[GeonamesRecordData]], Path]:
    """Return a factory writing a GeoNames dump into a temp directory."""

    def make(records: list[GeonamesRecordData]) -> Path:
        path = tmp_path / "US.txt"
        path.write_text(build_geonames(records), encoding="utf-8")
        return path

    return make
