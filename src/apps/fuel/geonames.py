"""Read the offline GeoNames US dump to find coordinates of cities."""

import logging
import tempfile
import zipfile
from collections.abc import Iterable, Iterator
from pathlib import Path

import requests

from src.apps.fuel.dto import Coordinates
from src.apps.fuel.exceptions import GeonamesDownloadError, GeonamesFileError
from src.apps.fuel.normalize import city_key
from src.contrib.geocoding.constants import GEONAMES_SOURCE

logger = logging.getLogger(__name__)

GEONAMES_URL = "https://download.geonames.org/export/dump/US.zip"
GEONAMES_MEMBER = "US.txt"
DOWNLOAD_TIMEOUT = 300
CHUNK_SIZE = 1024 * 1024

_COLUMNS = 19
_NAME, _ASCII_NAME, _LAT, _LON, _FEATURE_CLASS = 1, 2, 4, 5, 6
_ADMIN1, _POPULATION = 10, 14
_POPULATED_PLACE = "P"


def download_geonames(directory: Path) -> Path:
    """Download the GeoNames US archive into a directory.

    Args:
        directory: Existing directory to write ``US.zip`` into.

    Returns:
        Path of the downloaded archive.

    Raises:
        GeonamesDownloadError: If the download fails.

    """
    target = directory / "US.zip"
    logger.info("Downloading GeoNames dump from %s", GEONAMES_URL)
    try:
        with requests.get(GEONAMES_URL, stream=True, timeout=DOWNLOAD_TIMEOUT) as r:
            r.raise_for_status()
            with target.open("wb") as file:
                for chunk in r.iter_content(chunk_size=CHUNK_SIZE):
                    file.write(chunk)
    except requests.RequestException as exc:
        raise GeonamesDownloadError(f"Cannot download GeoNames: {exc}") from exc
    return target


def make_download_dir() -> Path:
    """Create a new empty directory for a downloaded GeoNames archive."""
    return Path(tempfile.mkdtemp(prefix="geonames-"))


def _iter_lines(path: Path) -> Iterator[str]:
    """Yield lines of a GeoNames dump given as ``.txt`` or ``.zip`` file."""
    if not path.is_file():
        raise GeonamesFileError(f"GeoNames file not found: {path}")
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            if GEONAMES_MEMBER not in archive.namelist():
                raise GeonamesFileError(f"{GEONAMES_MEMBER} is missing in {path}")
            with archive.open(GEONAMES_MEMBER) as raw:
                for line in raw:
                    yield line.decode("utf-8")
    else:
        with path.open(encoding="utf-8") as file:
            yield from file


def load_coordinates(
    path: Path, wanted: Iterable[tuple[str, str]]
) -> dict[tuple[str, str], Coordinates]:
    """Find coordinates of the wanted cities in a GeoNames dump.

    The most populated populated place wins when several places share a name.

    Args:
        path: GeoNames ``US.txt`` or ``US.zip``.
        wanted: Pairs of (normalized city key, state code) to look for.

    Returns:
        Coordinates of the pairs that were found.

    Raises:
        GeonamesFileError: If the file is missing or malformed.

    """
    wanted_set = set(wanted)
    best: dict[tuple[str, str], tuple[int, Coordinates]] = {}
    for line in _iter_lines(path):
        fields = line.rstrip("\n").split("\t")
        if len(fields) != _COLUMNS:
            raise GeonamesFileError(f"Unexpected GeoNames line layout in {path}")
        if fields[_FEATURE_CLASS] != _POPULATED_PLACE:
            continue
        population = int(fields[_POPULATION] or 0)
        coordinates = Coordinates(
            lat=float(fields[_LAT]), lon=float(fields[_LON]), source=GEONAMES_SOURCE
        )
        for name in {fields[_NAME], fields[_ASCII_NAME]}:
            key = (city_key(name), fields[_ADMIN1])
            if key not in wanted_set:
                continue
            if key not in best or population > best[key][0]:
                best[key] = (population, coordinates)
    return {key: value[1] for key, value in best.items()}
