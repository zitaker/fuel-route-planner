"""Render the route and fuel stops as a self-contained HTML map (folium)."""

import folium

from src.apps.planner.schemas import RouteResponse

START_COLOR = "green"
FINISH_COLOR = "red"
STOP_COLOR = "blue"


def render_map(result: RouteResponse) -> str:
    """Build an HTML page with the route line, start, finish and fuel stops.

    Args:
        result: Planned route; no external API is called.

    Returns:
        The HTML of the page.

    """
    line = [(lat, lon) for lon, lat in result.route.geometry.coordinates]
    fmap = folium.Map(tiles="OpenStreetMap")
    folium.PolyLine(line, color="#1565c0", weight=4, opacity=0.8).add_to(fmap)

    folium.Marker(
        (result.start.lat, result.start.lon),
        tooltip="Start",
        icon=folium.Icon(color=START_COLOR, icon="play"),
    ).add_to(fmap)
    folium.Marker(
        (result.finish.lat, result.finish.lon),
        tooltip="Finish",
        icon=folium.Icon(color=FINISH_COLOR, icon="stop"),
    ).add_to(fmap)

    for number, stop in enumerate(result.fuel_stops, start=1):
        popup = (
            f"<b>{number}. {stop.name}</b><br>{stop.city}, {stop.state}<br>"
            f"Mile {stop.route_mile:.0f}<br>"
            f"Price: ${stop.price_per_gallon:.3f}/gal<br>"
            f"Gallons: {stop.gallons:.2f}<br>Cost: ${stop.cost:.2f}"
        )
        folium.Marker(
            (stop.lat, stop.lon),
            tooltip=f"{number}. {stop.name}",
            popup=folium.Popup(popup, max_width=300),
            icon=folium.Icon(color=STOP_COLOR, icon="tint"),
        ).add_to(fmap)

    lats = [p[0] for p in line]
    lons = [p[1] for p in line]
    fmap.fit_bounds([(min(lats), min(lons)), (max(lats), max(lons))])
    html: str = fmap.get_root().render()
    return html
