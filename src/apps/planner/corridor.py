"""Find fuel stations near a route and their position along it."""

import numpy as np
from scipy.spatial import cKDTree

from src.apps.planner.dto import RouteStation
from src.apps.planner.geo import cumulative_miles, miles_to_chord, to_unit_vectors
from src.apps.planner.stations import StationIndex
from src.contrib.routing.dto import Route


def find_corridor_stations(
    route: Route, index: StationIndex, corridor_miles: float
) -> list[RouteStation]:
    """Return stations within ``corridor_miles`` of the route, with route miles.

    The position of a station is the mile of the nearest route vertex; mile
    values are scaled so that the route ends exactly at the provider distance.

    Args:
        route: The route.
        index: Index of all stations.
        corridor_miles: Maximum distance from the route.

    Returns:
        Corridor stations in no particular order.

    """
    points = np.array(route.coordinates)
    lon, lat = points[:, 0], points[:, 1]
    miles = cumulative_miles(lat, lon)
    if miles[-1] > 0:
        miles *= route.distance_miles / miles[-1]

    tree = cKDTree(to_unit_vectors(lat, lon))
    distances, nearest = tree.query(
        index.vectors, k=1, distance_upper_bound=miles_to_chord(corridor_miles)
    )
    found = np.flatnonzero(np.isfinite(distances))
    return [
        RouteStation(station=index.stations[i], route_mile=float(miles[nearest[i]]))
        for i in found
    ]
