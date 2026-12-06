"""Tests for route lookup: validation and caching."""

from typing import Any

import pytest

from src.contrib.routing.dto import Point
from src.contrib.routing.exceptions import PointOutsideUsaError, SamePointError
from src.contrib.routing.services import cache_key, get_route

CHICAGO = Point(41.8781, -87.6298)
MILWAUKEE = Point(43.0389, -87.9065)


class TestGetRoute:
    """Tests of ``get_route``."""

    def test_cache_miss_then_hit(self, ors_directions: Any) -> None:
        """The provider is called once; the second request is served from cache."""
        first = get_route(CHICAGO, MILWAUKEE)
        second = get_route(CHICAGO, MILWAUKEE)

        assert first == second
        assert ors_directions.call_count == 1

    def test_nearby_points_share_cache_entry(self, ors_directions: Any) -> None:
        """Coordinates differing below the rounding precision hit the same entry."""
        get_route(CHICAGO, MILWAUKEE)
        get_route(Point(41.87810001, -87.62980001), MILWAUKEE)

        assert ors_directions.call_count == 1

    @pytest.mark.parametrize("bad", [Point(51.5, -0.12), Point(35.0, 139.0)])
    def test_point_outside_usa(self, ors_directions: Any, bad: Point) -> None:
        """Points outside the USA are rejected before any provider call."""
        with pytest.raises(PointOutsideUsaError):
            get_route(bad, MILWAUKEE)
        with pytest.raises(PointOutsideUsaError):
            get_route(CHICAGO, bad)

        ors_directions.assert_not_called()

    def test_same_point(self, ors_directions: Any) -> None:
        """Identical start and finish are rejected."""
        with pytest.raises(SamePointError):
            get_route(CHICAGO, CHICAGO)

        ors_directions.assert_not_called()


class TestRoutingServices:
    """Single scenarios of the routing helpers."""

    def test_cache_key_is_rounded(self) -> None:
        """The key contains rounded coordinates only."""
        key = cache_key(Point(41.878123456, -87.629876543), MILWAUKEE)

        assert key == "route:41.8781,-87.6299:43.0389,-87.9065"
