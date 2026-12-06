"""Dataclass factories that reproduce real external API payloads.

The shapes were captured from real OpenRouteService / GeoNames responses and
trimmed to the fields the project reads, so tests run without the internet.
"""

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class GeocodeResultData:
    """One result of the ORS (Pelias) geocoding endpoint."""

    lat: float = 42.106331
    lon: float = -88.310654
    label: str = "West Dundee, IL, USA"
    region_a: str = "IL"

    def to_feature(self) -> dict[str, Any]:
        """Return the GeoJSON feature as ORS sends it."""
        return {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [self.lon, self.lat]},
            "properties": {
                "layer": "locality",
                "source": "whosonfirst",
                "name": self.label.split(",")[0],
                "confidence": 1,
                "accuracy": "centroid",
                "country_a": "USA",
                "region_a": self.region_a,
                "label": self.label,
            },
        }


@dataclass(frozen=True, slots=True)
class GeocodeResponseData:
    """Whole ORS geocoding response."""

    results: list[GeocodeResultData] = field(default_factory=list)

    def to_payload(self) -> dict[str, Any]:
        """Return the response dict that ``openrouteservice`` returns."""
        return {
            "geocoding": {"version": "0.2", "engine": {"name": "Pelias"}},
            "type": "FeatureCollection",
            "features": [result.to_feature() for result in self.results],
        }
