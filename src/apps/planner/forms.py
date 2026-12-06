"""Forms of the planner app."""

from django import forms

from src.contrib.routing.dto import Point


def _coordinate(label: str, limit: float, initial: float) -> forms.FloatField:
    """Build a coordinate field limited to ``[-limit, limit]`` degrees."""
    return forms.FloatField(
        label=label, min_value=-limit, max_value=limit, initial=initial
    )


class RouteForm(forms.Form):
    """Start and finish coordinates of a route."""

    start_lat = _coordinate("Start latitude", 90, 40.7128)
    start_lon = _coordinate("Start longitude", 180, -74.006)
    finish_lat = _coordinate("Finish latitude", 90, 34.0522)
    finish_lon = _coordinate("Finish longitude", 180, -118.2437)

    def start(self) -> Point:
        """Return the start point of validated data."""
        return Point(
            lat=self.cleaned_data["start_lat"], lon=self.cleaned_data["start_lon"]
        )

    def finish(self) -> Point:
        """Return the finish point of validated data."""
        return Point(
            lat=self.cleaned_data["finish_lat"], lon=self.cleaned_data["finish_lon"]
        )
