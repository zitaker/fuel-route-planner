"""Management command that imports fuel prices and station coordinates."""

import shutil
from argparse import ArgumentParser
from dataclasses import asdict
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from src.apps.fuel.geonames import download_geonames, make_download_dir
from src.apps.fuel.services import import_fuel_prices, ors_geocoder
from src.contrib.exceptions import FuelRouteException

DEFAULT_CSV = settings.ROOT_DIR / "data" / "fuel-prices-for-be-assessment.csv"


class Command(BaseCommand):
    """Import fuel stations from the CSV file into the database."""

    help = "Import fuel prices from CSV and attach coordinates to stations."

    def add_arguments(self, parser: ArgumentParser) -> None:
        """Declare command line options."""
        parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
        source = parser.add_mutually_exclusive_group()
        source.add_argument(
            "--geonames", type=Path, help="Path of a GeoNames US.txt or US.zip."
        )
        source.add_argument(
            "--download-geonames",
            action="store_true",
            help="Download the GeoNames US dump into a temporary directory.",
        )
        parser.add_argument(
            "--no-geocode",
            action="store_true",
            help="Do not call OpenRouteService for cities missing in GeoNames.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        """Run the import and print a summary."""
        geonames: Path | None = options["geonames"]
        download_dir: Path | None = None
        try:
            if options["download_geonames"]:
                download_dir = make_download_dir()
                geonames = download_geonames(download_dir)
            report = import_fuel_prices(
                csv_path=options["csv"],
                geonames_path=geonames,
                geocoder=None if options["no_geocode"] else ors_geocoder,
            )
        except FuelRouteException as exc:
            raise CommandError(str(exc)) from exc
        finally:
            if download_dir is not None:
                shutil.rmtree(download_dir, ignore_errors=True)

        for name, value in asdict(report).items():
            self.stdout.write(f"{name}: {value}")
