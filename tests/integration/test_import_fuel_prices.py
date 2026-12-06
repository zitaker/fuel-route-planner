"""Integration tests of the fuel prices import."""

from collections.abc import Callable
from io import StringIO
from pathlib import Path
from typing import Any

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from src.apps.fuel.dto import Coordinates
from src.apps.fuel.models import CityLocation, FuelStation
from src.apps.fuel.services import import_fuel_prices
from tests.factories import (
    CsvRowData,
    GeocodeResponseData,
    GeocodeResultData,
    GeonamesRecordData,
)

pytestmark = pytest.mark.django_db


class TestImportFuelPrices:
    """Tests of ``import_fuel_prices``."""

    def test_import_deduplicates_by_cheapest_price(
        self,
        csv_file: Callable[[list[CsvRowData]], Path],
        geonames_file: Callable[[list[GeonamesRecordData]], Path],
    ) -> None:
        """One station is kept per OPIS id with the lowest price."""
        csv_path = csv_file(
            [
                CsvRowData(opis_id="20", name="A", price="3.9"),
                CsvRowData(opis_id="20", name="B", price="3.5"),
                CsvRowData(opis_id="21", name="C", price="4.0"),
            ]
        )
        geonames = geonames_file([GeonamesRecordData(name="Big Cabin", state="OK")])

        report = import_fuel_prices(csv_path, geonames, geocoder=None)

        assert report.stations_imported == 2
        assert FuelStation.objects.get(opis_id=20).name == "B"
        assert str(FuelStation.objects.get(opis_id=20).price) == "3.50000000"

    def test_invalid_and_non_us_rows_are_skipped(
        self,
        csv_file: Callable[[list[CsvRowData]], Path],
        geonames_file: Callable[[list[GeonamesRecordData]], Path],
    ) -> None:
        """Invalid rows and Canadian provinces are counted and skipped."""
        csv_path = csv_file(
            [
                CsvRowData(opis_id="1"),
                CsvRowData(opis_id="2", price="-1"),
                CsvRowData(opis_id="3", state="ON", city="Toronto"),
            ]
        )
        geonames = geonames_file([GeonamesRecordData(name="Big Cabin", state="OK")])

        report = import_fuel_prices(csv_path, geonames, geocoder=None)

        assert (report.rows_read, report.invalid_rows, report.non_us_rows) == (3, 1, 1)
        assert FuelStation.objects.count() == 1

    def test_import_is_idempotent(
        self,
        csv_file: Callable[[list[CsvRowData]], Path],
        geonames_file: Callable[[list[GeonamesRecordData]], Path],
    ) -> None:
        """Running the import twice does not duplicate anything and uses the cache."""
        csv_path = csv_file([CsvRowData()])
        geonames = geonames_file([GeonamesRecordData(name="Big Cabin", state="OK")])

        import_fuel_prices(csv_path, geonames, geocoder=None)
        report = import_fuel_prices(csv_path, None, geocoder=None)

        assert FuelStation.objects.count() == 1
        assert CityLocation.objects.count() == 1
        assert report.cities_cached == 1

    def test_geocoder_fills_cities_missing_in_geonames(
        self,
        csv_file: Callable[[list[CsvRowData]], Path],
        geonames_file: Callable[[list[GeonamesRecordData]], Path],
    ) -> None:
        """Cities absent from GeoNames are geocoded and stored."""
        csv_path = csv_file([CsvRowData(city="Dundee", state="IL")])
        geonames = geonames_file([GeonamesRecordData(name="Other", state="OK")])

        report = import_fuel_prices(
            csv_path,
            geonames,
            geocoder=lambda city, state: Coordinates(1.0, 2.0, "ors"),
        )

        assert report.cities_from_geocoder == 1
        assert FuelStation.objects.get().lat == 1.0
        assert CityLocation.objects.get().source == "ors"

    def test_station_without_location_is_skipped(
        self,
        csv_file: Callable[[list[CsvRowData]], Path],
    ) -> None:
        """A station whose city cannot be located is not imported."""
        report = import_fuel_prices(csv_file([CsvRowData()]), None, geocoder=None)

        assert report.stations_without_location == 1
        assert FuelStation.objects.count() == 0

    def test_removed_station_is_deleted(
        self,
        csv_file: Callable[[list[CsvRowData]], Path],
    ) -> None:
        """Stations that are no longer in the CSV are removed."""
        geocoder = lambda city, state: Coordinates(1.0, 2.0, "ors")
        import_fuel_prices(
            csv_file([CsvRowData(opis_id="1"), CsvRowData(opis_id="2")]), None, geocoder
        )
        import_fuel_prices(csv_file([CsvRowData(opis_id="1")]), None, geocoder)

        assert list(FuelStation.objects.values_list("opis_id", flat=True)) == [1]


class TestImportCommand:
    """Tests of the ``import_fuel_prices`` command."""

    def test_command_uses_ors_fallback(
        self, csv_file: Callable[[list[CsvRowData]], Path], ors_geocode: Any
    ) -> None:
        """The command geocodes through ORS when GeoNames is not given."""
        ors_geocode.return_value = GeocodeResponseData(
            [GeocodeResultData(region_a="OK")]
        ).to_payload()
        out = StringIO()

        call_command("import_fuel_prices", csv=csv_file([CsvRowData()]), stdout=out)

        assert "stations_imported: 1" in out.getvalue()
        assert ors_geocode.call_count == 1

    def test_command_reports_missing_file(self, tmp_path: Path) -> None:
        """A missing CSV becomes a CommandError."""
        with pytest.raises(CommandError):
            call_command(
                "import_fuel_prices", csv=tmp_path / "none.csv", no_geocode=True
            )


class TestFuelAdmin:
    """Single scenarios of the fuel admin."""

    def test_admin_lists_stations(
        self, admin_client: Any, csv_file: Callable[[list[CsvRowData]], Path]
    ) -> None:
        """Imported stations are visible in the admin."""
        import_fuel_prices(
            csv_file([CsvRowData()]), None, lambda c, s: Coordinates(1.0, 2.0, "ors")
        )

        response = admin_client.get("/admin/fuel/fuelstation/?q=cabin")

        assert response.status_code == 200
        assert b"WOODSHED" in response.content
