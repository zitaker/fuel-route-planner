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


@dataclass(frozen=True, slots=True)
class GeonamesRecordData:
    """One line of the GeoNames ``US.txt`` dump (19 tab separated columns)."""

    name: str = "Amchitka"
    ascii_name: str | None = None
    lat: float = 51.56722
    lon: float = 178.8775
    feature_class: str = "P"
    state: str = "AK"
    population: int = 0

    def to_line(self) -> str:
        """Return the record as a dump line."""
        columns = [
            "4045510",
            self.name,
            self.ascii_name or self.name,
            "",
            str(self.lat),
            str(self.lon),
            self.feature_class,
            "PPL",
            "US",
            "",
            self.state,
            "016",
            "",
            "",
            str(self.population),
            "",
            "30",
            "America/Adak",
            "2010-01-30",
        ]
        return "\t".join(columns)


@dataclass(frozen=True, slots=True)
class CsvRowData:
    """One row of the fuel prices CSV."""

    opis_id: str = "7"
    name: str = "WOODSHED OF BIG CABIN"
    address: str = "I-44, EXIT 283 & US-69"
    city: str = "Big Cabin"
    state: str = "OK"
    price: str = "3.00733333"

    def to_line(self) -> str:
        """Return the row as a CSV line."""
        return (
            f'{self.opis_id},{self.name},"{self.address}",{self.city},'
            f"{self.state},307,{self.price}"
        )


CSV_HEADER = "OPIS Truckstop ID,Truckstop Name,Address,City,State,Rack ID,Retail Price"


def build_csv(rows: list[CsvRowData]) -> str:
    """Return CSV text with the project header and the given rows."""
    return "\n".join([CSV_HEADER, *(row.to_line() for row in rows)]) + "\n"


def build_geonames(records: list[GeonamesRecordData]) -> str:
    """Return GeoNames dump text for the given records."""
    return "\n".join(record.to_line() for record in records) + "\n"


@dataclass(frozen=True, slots=True)
class DirectionsResponseData:
    """ORS directions response (``format="geojson"``) with a single route."""

    coordinates: tuple[tuple[float, float], ...] = (
        (-87.629771, 41.8781),
        (-87.629757, 41.877512),
        (-87.906500, 43.038896),
    )
    distance_m: float = 148240.9
    duration_s: float = 6132.4

    def to_payload(self) -> dict[str, Any]:
        """Return the response dict that ``openrouteservice`` returns."""
        lons = [c[0] for c in self.coordinates]
        lats = [c[1] for c in self.coordinates]
        bbox = [min(lons), min(lats), max(lons), max(lats)]
        summary = {"distance": self.distance_m, "duration": self.duration_s}
        return {
            "type": "FeatureCollection",
            "bbox": bbox,
            "features": [
                {
                    "type": "Feature",
                    "bbox": bbox,
                    "geometry": {
                        "type": "LineString",
                        "coordinates": [list(c) for c in self.coordinates],
                    },
                    "properties": {
                        "segments": [{**summary}],
                        "summary": summary,
                        "way_points": [0, len(self.coordinates) - 1],
                    },
                }
            ],
            "metadata": {
                "service": "routing",
                "engine": {"version": "10.1.1"},
                "query": {"profile": "driving-car", "format": "geojson"},
            },
        }


def straight_route(
    start: tuple[float, float], finish: tuple[float, float], points: int = 11
) -> tuple[tuple[float, float], ...]:
    """Return ``points`` evenly spaced ``(lon, lat)`` pairs from start to finish."""
    return tuple(
        (
            start[0] + (finish[0] - start[0]) * i / (points - 1),
            start[1] + (finish[1] - start[1]) * i / (points - 1),
        )
        for i in range(points)
    )


@dataclass(frozen=True, slots=True)
class StationRowData:
    """Values of a ``FuelStation`` database row."""

    opis_id: int = 1
    name: str = "TEST STOP"
    address: str = "I-80, EXIT 1"
    city: str = "Somewhere"
    state: str = "NE"
    price: str = "3.000"
    lat: float = 41.0
    lon: float = -100.0

    def create(self) -> Any:
        """Save the row and return the ``FuelStation`` model instance."""
        from src.apps.fuel.models import FuelStation

        return FuelStation.objects.create(**asdict(self))
