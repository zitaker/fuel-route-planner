"""Tests for the fuel stop optimizer."""

import random
from decimal import Decimal

import pytest

from src.apps.planner.dto import RouteStation, Station
from src.apps.planner.exceptions import RouteUnreachableError
from src.apps.planner.optimizer import plan_fuel_stops

RANGE = 500.0
MPG = 10.0


def at(mile: float, price: float, opis_id: int = 0) -> RouteStation:
    """Build a station at a route mile."""
    station = Station(opis_id, f"S{mile}", "", "City", "NE", 0.0, 0.0, price)
    return RouteStation(station, mile)


def plan(stations: list[RouteStation], distance: float):  # type: ignore[no-untyped-def]
    """Run the optimizer with the default vehicle."""
    return plan_fuel_stops(stations, distance, RANGE, MPG)


def _optimal_cost(stations: list[RouteStation], distance: int) -> float | None:
    """Exact minimum cost by dynamic programming over integer miles of fuel."""
    nodes = sorted(stations, key=lambda s: s.route_mile)
    best: dict[tuple[int, int], float] = {}  # (node index, fuel) -> cost
    points = [(0, 0.0)] + [(int(s.route_mile), s.station.price) for s in nodes]
    points.append((distance, 0.0))
    states: dict[int, dict[int, float]] = {0: {int(RANGE): 0.0}}
    for i in range(len(points) - 1):
        for fuel, cost in sorted(states.get(i, {}).items()):
            options = [(fuel, cost)]
            if i > 0:
                options = [
                    (f, cost + (f - fuel) * points[i][1] / MPG)
                    for f in range(fuel, int(RANGE) + 1)
                ]
            for f, c in options:
                for k in range(i + 1, len(points)):
                    d = points[k][0] - points[i][0]
                    if d > f:
                        break
                    slot = states.setdefault(k, {})
                    if c < slot.get(f - d, float("inf")):
                        slot[f - d] = c
    del best
    final = states.get(len(points) - 1)
    return min(final.values()) if final else None


class TestPlanFuelStops:
    """Tests of ``plan_fuel_stops``."""

    def test_short_route_needs_no_fuel(self) -> None:
        """A route within one tank costs nothing: the initial tank is free."""
        result = plan([at(100, 3.0)], 400)

        assert result.stops == ()
        assert result.total_cost == Decimal("0.00")

    def test_route_exactly_one_tank(self) -> None:
        """A route equal to the range is driven without stops."""
        assert plan([], 500).stops == ()

    def test_single_stop_buys_just_enough_to_finish(self) -> None:
        """Only the missing fuel is bought, not a full tank."""
        result = plan([at(300, 3.0)], 700)

        assert len(result.stops) == 1
        # Arrive with 200 miles of fuel, 400 miles left: buy 200 miles = 20 gallons.
        assert result.stops[0].gallons == Decimal("20.000")
        assert result.total_cost == Decimal("60.00")

    def test_cheaper_station_ahead_means_buy_only_to_reach_it(self) -> None:
        """At an expensive station buy just enough to reach the cheaper one."""
        result = plan([at(200, 4.0), at(400, 3.0)], 800)

        by_mile = {s.route_mile: s for s in result.stops}
        # The first station is passed without buying: free fuel reaches mile 400.
        assert 200 not in by_mile
        assert by_mile[400].gallons == Decimal("30.000")

    def test_fills_up_at_the_cheapest_when_nothing_cheaper_ahead(self) -> None:
        """Fill the tank at a station if nothing cheaper is within range."""
        result = plan([at(100, 3.0), at(550, 4.0)], 1000)

        # After mile 100 (price 3.0) the tank is filled; mile 550 is expensive.
        assert result.stops[0].route_mile == 100
        assert result.stops[0].gallons == Decimal("10.000")
        assert result.stops[1].route_mile == 550

    def test_cheapest_in_window_is_chosen_to_drive_to(self) -> None:
        """When filling up, the next target is the cheapest reachable station."""
        result = plan([at(100, 3.0), at(300, 3.5), at(450, 3.2)], 900)

        assert [s.route_mile for s in result.stops][:2] == [100, 450]

    def test_unreachable_gap_raises(self) -> None:
        """A gap longer than the range between stations is an error."""
        with pytest.raises(RouteUnreachableError):
            plan([at(100, 3.0)], 1000)

    def test_no_station_before_tank_is_empty_raises(self) -> None:
        """The first station must be reachable on the initial tank."""
        with pytest.raises(RouteUnreachableError):
            plan([at(600, 3.0)], 1000)

    def test_station_beyond_the_finish_is_ignored(self) -> None:
        """Stations past the route end are not used."""
        assert plan([at(950, 1.0)], 400).stops == ()

    @pytest.mark.parametrize("seed", range(30))
    def test_matches_exact_dynamic_programming(self, seed: int) -> None:
        """The greedy result equals the exact optimum on random instances."""
        rng = random.Random(seed)
        distance = rng.randrange(600, 1600)
        miles = sorted(rng.sample(range(1, distance), rng.randrange(5, 14)))
        stations = [
            at(m, rng.randrange(250, 450) / 100, i) for i, m in enumerate(miles)
        ]
        expected = _optimal_cost(stations, distance)

        if expected is None:
            with pytest.raises(RouteUnreachableError):
                plan(stations, distance)
            return

        result = plan(stations, distance)
        # Gallons are rounded to 0.001 and costs to cents per stop.
        assert float(result.total_cost) == pytest.approx(expected, abs=0.01 * 16)
