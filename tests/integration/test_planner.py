"""Integration tests: corridor search and planning on database stations."""

from typing import Any

import pytest

from src.apps.planner.corridor import find_corridor_stations
from src.apps.planner.exceptions import RouteUnreachableError, StationsNotImportedError
from src.apps.planner.services import plan_route
from src.apps.planner.stations import get_station_index
from src.contrib.routing.dto import Point, Route
from tests.factories import DirectionsResponseData, StationRowData, straight_route

pytestmark = pytest.mark.django_db

# A west-to-east line at 40N from -100 to -85 is roughly 790 miles long.
START = Point(40.0, -100.0)
FINISH = Point(40.0, -85.0)


def _route_payload() -> dict[str, Any]:
    return DirectionsResponseData(
        coordinates=straight_route((-100.0, 40.0), (-85.0, 40.0), 200),
        distance_m=790 * 1609.344,
    ).to_payload()


class TestPlanRoute:
    """Tests of ``plan_route``."""

    def test_plan_route_end_to_end(self, ors_directions: Any) -> None:
        """Route and stations give a plan; the provider is called once."""
        ors_directions.return_value = _route_payload()
        StationRowData(opis_id=1, price="3.500", lat=40.0, lon=-95.0).create()
        StationRowData(opis_id=2, price="3.000", lat=40.0, lon=-90.0).create()

        result = plan_route(START, FINISH)

        assert ors_directions.call_count == 1
        # The free tank does not reach the cheap station, so a little is bought at
        # the first one; most of the fuel is bought at the cheaper second station.
        first, second = result.fuel.stops
        assert (first.station.opis_id, second.station.opis_id) == (1, 2)
        assert first.gallons < second.gallons
        assert result.fuel.total_cost > 0

    def test_plan_route_unreachable(self, ors_directions: Any) -> None:
        """Without stations in the corridor a long route is unreachable."""
        ors_directions.return_value = _route_payload()
        StationRowData(opis_id=1, lat=45.0, lon=-95.0).create()  # far off the route

        with pytest.raises(RouteUnreachableError):
            plan_route(START, FINISH)


class TestPlannerServices:
    """Single scenarios of the planner helpers."""

    def test_no_stations_in_database(self) -> None:
        """An empty table is reported with a clear error."""
        with pytest.raises(StationsNotImportedError):
            get_station_index()

    def test_corridor_keeps_only_near_stations(self) -> None:
        """Stations farther than the corridor are dropped."""
        StationRowData(opis_id=1, lat=40.05, lon=-95.0).create()  # about 3.5 miles
        StationRowData(opis_id=2, lat=41.0, lon=-95.0).create()  # about 69 miles
        route = Route(
            straight_route((-100.0, 40.0), (-85.0, 40.0), 200), 790 * 1609.344, 1
        )

        found = find_corridor_stations(route, get_station_index(), 10.0)

        assert [s.station.opis_id for s in found] == [1]
        assert 250 < found[0].route_mile < 350
