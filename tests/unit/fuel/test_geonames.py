"""Tests for reading the GeoNames dump and downloading it."""

import zipfile
from collections.abc import Callable
from pathlib import Path

import pytest
import requests
from pytest_mock import MockerFixture

from src.apps.fuel.exceptions import GeonamesDownloadError, GeonamesFileError
from src.apps.fuel.geonames import download_geonames, load_coordinates
from tests.factories import GeonamesRecordData, build_geonames


class TestLoadCoordinates:
    """Tests of ``load_coordinates``."""

    def test_finds_most_populated_place(
        self,
        geonames_file: Callable[[list[GeonamesRecordData]], Path],
    ) -> None:
        """When names collide the most populated place wins."""
        path = geonames_file(
            [
                GeonamesRecordData(
                    name="Dallas", state="TX", lat=1, lon=1, population=5
                ),
                GeonamesRecordData(
                    name="Dallas", state="TX", lat=2, lon=2, population=9
                ),
            ]
        )

        result = load_coordinates(path, [("dallas", "TX")])

        assert result[("dallas", "TX")].lat == 2
        assert result[("dallas", "TX")].source == "geonames"

    def test_ignores_unwanted_and_non_places(
        self,
        geonames_file: Callable[[list[GeonamesRecordData]], Path],
    ) -> None:
        """Only populated places of wanted cities are returned."""
        path = geonames_file(
            [
                GeonamesRecordData(name="Dallas", state="TX", feature_class="H"),
                GeonamesRecordData(name="Austin", state="TX"),
            ]
        )

        assert load_coordinates(path, [("dallas", "TX")]) == {}

    def test_matches_ascii_name(
        self,
        geonames_file: Callable[[list[GeonamesRecordData]], Path],
    ) -> None:
        """The ASCII name is matched as well as the primary name."""
        path = geonames_file(
            [GeonamesRecordData(name="Cañon City", ascii_name="Canon City", state="CO")]
        )

        assert ("canoncity", "CO") in load_coordinates(path, [("canoncity", "CO")])

    def test_reads_zip_archive(self, tmp_path: Path) -> None:
        """A ``US.zip`` archive is read directly."""
        archive = tmp_path / "US.zip"
        with zipfile.ZipFile(archive, "w") as file:
            file.writestr(
                "US.txt", build_geonames([GeonamesRecordData(name="Reno", state="NV")])
            )

        assert ("reno", "NV") in load_coordinates(archive, [("reno", "NV")])

    def test_missing_file(self, tmp_path: Path) -> None:
        """A missing file is a project error."""
        with pytest.raises(GeonamesFileError):
            load_coordinates(tmp_path / "nope.txt", [])

    def test_malformed_line(self, tmp_path: Path) -> None:
        """A line with the wrong number of columns is rejected."""
        path = tmp_path / "US.txt"
        path.write_text("a\tb\n", encoding="utf-8")

        with pytest.raises(GeonamesFileError):
            load_coordinates(path, [])


class TestDownloadGeonames:
    """Tests of ``download_geonames``."""

    def test_download_writes_archive(
        self, tmp_path: Path, mocker: MockerFixture
    ) -> None:
        """The download streams the archive into the given directory."""
        response = mocker.MagicMock()
        response.__enter__.return_value = response
        response.iter_content.return_value = [b"abc", b"def"]
        get = mocker.patch("src.apps.fuel.geonames.requests.get", return_value=response)

        target = download_geonames(tmp_path)

        assert target.read_bytes() == b"abcdef"
        assert get.call_args.args[0].startswith("https://download.geonames.org/")

    def test_download_failure(self, tmp_path: Path, mocker: MockerFixture) -> None:
        """Network errors become GeonamesDownloadError."""
        mocker.patch(
            "src.apps.fuel.geonames.requests.get",
            side_effect=requests.ConnectionError("offline"),
        )

        with pytest.raises(GeonamesDownloadError):
            download_geonames(tmp_path)
