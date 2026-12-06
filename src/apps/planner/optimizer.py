"""Cost-optimal fuel stop selection (pure algorithm, no Django)."""

from bisect import bisect_right
from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal

from src.apps.planner.dto import FuelPlan, FuelStop, RouteStation
from src.apps.planner.exceptions import RouteUnreachableError

CENT = Decimal("0.01")
MILLI = Decimal("0.001")
EPSILON = 1e-9


def plan_fuel_stops(
    stations: Sequence[RouteStation],
    distance_miles: float,
    range_miles: float,
    mpg: float,
) -> FuelPlan:
    """Choose where and how much fuel to buy to minimize the total cost.

    The vehicle starts with a full tank and the fuel in it is free. Fuel can be
    bought in any amount, so the greedy rule is optimal. At a station:

    * if a cheaper station is within range, buy just enough to reach it;
    * otherwise, if the finish is within range, buy just enough to reach it;
    * otherwise fill the tank and drive to the cheapest station within range.

    Args:
        stations: Stations near the route with their route miles.
        distance_miles: Route length.
        range_miles: Distance a full tank covers.
        mpg: Miles per gallon.

    Returns:
        The plan with stops, total cost and gallons.

    Raises:
        RouteUnreachableError: If the next station or the finish is farther than
            the vehicle range from the current position.

    """
    ordered = sorted(
        (s for s in stations if s.route_mile < distance_miles),
        key=lambda s: s.route_mile,
    )
    miles = [s.route_mile for s in ordered]

    def window(position: float) -> list[RouteStation]:
        """Stations strictly ahead of ``position`` and within one full tank."""
        first = bisect_right(miles, position + EPSILON)
        last = bisect_right(miles, position + range_miles + EPSILON)
        return ordered[first:last]

    purchases: list[tuple[RouteStation, float]] = []
    position = 0.0
    fuel = range_miles  # miles of fuel in the tank
    current: RouteStation | None = None

    while True:
        remaining = distance_miles - position
        ahead = window(position)

        if current is None:
            # At the start the tank is full and nothing can be bought.
            if remaining <= fuel + EPSILON:
                break
            _require_ahead(ahead, position, range_miles)
            target = ahead[0]
            buy = 0.0
        else:
            cheaper = next(
                (s for s in ahead if s.station.price < current.station.price), None
            )
            if cheaper is not None:
                target = cheaper
                buy = max(0.0, cheaper.route_mile - position - fuel)
            elif remaining <= range_miles + EPSILON:
                purchases.append((current, max(0.0, remaining - fuel)))
                break
            else:
                _require_ahead(ahead, position, range_miles)
                target = min(ahead, key=lambda s: (s.station.price, s.route_mile))
                buy = range_miles - fuel
            if buy > EPSILON:
                purchases.append((current, buy))

        fuel += buy - (target.route_mile - position)
        position, current = target.route_mile, target

    return _finalize(purchases, distance_miles, mpg)


def _require_ahead(
    ahead: list[RouteStation], position: float, range_miles: float
) -> None:
    """Raise if there is no station within the vehicle range ahead."""
    if not ahead:
        raise RouteUnreachableError(
            f"No fuel station within {range_miles:.0f} miles after mile "
            f"{position:.0f}; the route cannot be completed"
        )


def _finalize(
    purchases: list[tuple[RouteStation, float]], distance_miles: float, mpg: float
) -> FuelPlan:
    """Convert purchases (miles of fuel) to a plan with gallons and money."""
    stops: list[FuelStop] = []
    for route_station, fuel_miles in purchases:
        gallons = (Decimal(str(fuel_miles)) / Decimal(str(mpg))).quantize(
            MILLI, rounding=ROUND_HALF_UP
        )
        price = Decimal(str(route_station.station.price))
        stops.append(
            FuelStop(
                station=route_station.station,
                route_mile=route_station.route_mile,
                gallons=gallons,
                price=price,
                cost=(gallons * price).quantize(CENT, rounding=ROUND_HALF_UP),
            )
        )
    return FuelPlan(
        stops=tuple(stops),
        total_cost=sum((s.cost for s in stops), Decimal("0.00")),
        total_gallons=sum((s.gallons for s in stops), Decimal("0.000")),
        distance_miles=distance_miles,
    )
