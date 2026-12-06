"""Tests for the directions client (ORS response is mocked)."""

from typing import Any

import pytest

from src.contrib.ors.exceptions import OrsInvalidResponseError
from src.contrib.routing.client import fetch_route
from src.contrib.routing.dto import Point
from tests.factories import DirectionsResponseData


class TestFetchRoute:
    """Tests of ``fetch_route``."""

    def test_fetch_route_maps_response(self, ors_directions: Any) -> None:
        """The response is converted to a Route dataclass."""
        ors_directions.return_value = DirectionsResponseData(
            coordinates=((-87.6, 41.8), (-87.9, 43.0)),
            distance_m=1609.344,
            duration_s=60,
        ).to_payload()

        route = fetch_route(Point(41.8, -87.6), Point(43.0, -87.9))

        assert route.coordinates == ((-87.6, 41.8), (-87.9, 43.0))
        assert route.distance_miles == pytest.approx(1.0)
        assert route.duration_s == 60

    def test_fetch_route_makes_one_call_with_lon_lat_order(
        self, ors_directions: Any
    ) -> None:
        """One directions call is made; ORS expects ``(lon, lat)``."""
        fetch_route(Point(41.8, -87.6), Point(43.0, -87.9))

        ors_directions.assert_called_once()
        args = ors_directions.call_args
        assert args.args[1] == ((-87.6, 41.8), (-87.9, 43.0))
        assert args.kwargs["format"] == "geojson"
        assert args.kwargs["instructions"] is False

    @pytest.mark.parametrize("payload", [{}, {"features": []}, {"features": [{}]}])
    def test_malformed_response(
        self, ors_directions: Any, payload: dict[str, Any]
    ) -> None:
        """Unexpected response shapes raise a project error."""
        ors_directions.return_value = payload

        with pytest.raises(OrsInvalidResponseError):
            fetch_route(Point(41.8, -87.6), Point(43.0, -87.9))
