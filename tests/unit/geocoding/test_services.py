"""Tests for city geocoding (ORS response is mocked)."""

from typing import Any

import pytest

from src.contrib.geocoding.services import geocode_city
from src.contrib.ors.exceptions import OrsInvalidResponseError
from tests.factories import GeocodeResponseData, GeocodeResultData


class TestGeocodeCity:
    """Tests of ``geocode_city``."""

    def test_returns_point_for_matching_state(self, ors_geocode: Any) -> None:
        """The first result in the requested state is returned."""
        ors_geocode.return_value = GeocodeResponseData(
            [GeocodeResultData(lat=42.1, lon=-88.3, label="West Dundee, IL, USA")]
        ).to_payload()

        point = geocode_city("Dundee", "IL")

        assert point is not None
        assert (point.lat, point.lon) == (42.1, -88.3)
        ors_geocode.assert_called_once()
        assert ors_geocode.call_args.kwargs["text"] == "Dundee, IL, USA"

    def test_ignores_result_from_other_state(self, ors_geocode: Any) -> None:
        """A result from another state is not accepted."""
        ors_geocode.return_value = GeocodeResponseData(
            [GeocodeResultData(region_a="MI")]
        ).to_payload()

        assert geocode_city("Dundee", "IL") is None

    def test_no_results(self, ors_geocode: Any) -> None:
        """An empty response gives None."""
        ors_geocode.return_value = GeocodeResponseData().to_payload()

        assert geocode_city("Nowhere", "IL") is None

    def test_malformed_response(self, ors_geocode: Any) -> None:
        """A response of unexpected shape is a project error."""
        ors_geocode.return_value = {"features": [{"geometry": 1}]}

        with pytest.raises(OrsInvalidResponseError):
            geocode_city("Dundee", "IL")
