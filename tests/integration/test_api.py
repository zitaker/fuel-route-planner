"""Integration tests of the HTTP API (the routing provider is mocked)."""

from typing import Any

import pytest
from django.test import Client

from tests.factories import DirectionsResponseData, StationRowData, straight_route

pytestmark = pytest.mark.django_db

BODY = {"start": {"lat": 40.0, "lon": -100.0}, "finish": {"lat": 40.0, "lon": -85.0}}


@pytest.fixture
def prepared(ors_directions: Any) -> Any:
    """Mock a ~790 mile route and create two stations next to it."""
    ors_directions.return_value = DirectionsResponseData(
        coordinates=straight_route((-100.0, 40.0), (-85.0, 40.0), 200),
        distance_m=790 * 1609.344,
        duration_s=3600 * 12,
    ).to_payload()
    StationRowData(
        opis_id=1, name="FIRST STOP", price="3.500", lat=40.0, lon=-95.0
    ).create()
    StationRowData(
        opis_id=2, name="SECOND STOP", price="3.000", lat=40.0, lon=-90.0
    ).create()
    return ors_directions


def post(client: Client, body: dict[str, Any] = BODY) -> Any:
    """POST a route request as JSON."""
    return client.post("/api/route/", data=body, content_type="application/json")


class TestRouteEndpoint:
    """Tests of ``POST /api/route/``."""

    def test_route_response(self, client: Client, prepared: Any) -> None:
        """The response has the route, stops, totals and a map link."""
        response = post(client)

        assert response.status_code == 200
        data = response.json()
        assert data["route"]["distance_miles"] == 790.0
        assert data["route"]["duration_hours"] == 12.0
        assert data["route"]["geometry"]["type"] == "LineString"
        assert [s["name"] for s in data["fuel_stops"]] == ["FIRST STOP", "SECOND STOP"]
        assert data["total_cost"] == pytest.approx(
            sum(s["cost"] for s in data["fuel_stops"])
        )
        assert data["assumptions"]["initial_tank"] == "full"
        assert data["map_url"].startswith("http://testserver/api/route/map/")

    def test_geometry_is_simplified(self, client: Client, prepared: Any) -> None:
        """A straight line collapses to few points in the response."""
        data = post(client).json()

        assert len(data["route"]["geometry"]["coordinates"]) < 10

    def test_provider_called_once_then_cached(
        self, client: Client, prepared: Any
    ) -> None:
        """One provider call on a cache miss and none on a hit."""
        post(client)
        post(client)

        assert prepared.call_count == 1

    def test_point_outside_usa(self, client: Client, prepared: Any) -> None:
        """Points outside the USA are rejected without a provider call."""
        body = {"start": {"lat": 51.5, "lon": -0.12}, "finish": BODY["finish"]}

        response = post(client, body)

        assert response.status_code == 422
        assert response.json()["error"]["code"] == "point_outside_usa"
        prepared.assert_not_called()

    def test_invalid_body(self, client: Client) -> None:
        """A malformed body gives a validation error with details."""
        response = post(client, {"start": {"lat": 100, "lon": 0}})

        assert response.status_code == 422
        assert response.json()["error"]["code"] == "validation_error"

    def test_unreachable_route(self, client: Client, prepared: Any) -> None:
        """A route without stations in range gives route_unreachable."""
        from src.apps.fuel.models import FuelStation

        FuelStation.objects.filter(opis_id=2).delete()
        FuelStation.objects.filter(opis_id=1).update(lat=45.0)

        response = post(client)

        assert response.status_code == 422
        assert response.json()["error"]["code"] == "route_unreachable"

    def test_no_stations_imported(self, client: Client, ors_directions: Any) -> None:
        """An empty stations table is a 503 with a clear code."""
        response = post(client)

        assert response.status_code == 503
        assert response.json()["error"]["code"] == "no_stations"

    def test_provider_failure_is_bad_gateway(
        self, client: Client, prepared: Any
    ) -> None:
        """Provider errors are mapped to 502 without leaking internals."""
        from openrouteservice import exceptions

        prepared.side_effect = exceptions.ApiError(500, "boom")

        response = post(client)

        assert response.status_code == 502
        assert response.json()["error"]["code"] == "ors_api_error"


class TestRouteMapEndpoint:
    """Tests of ``GET /api/route/map/<id>/``."""

    def test_map_contains_all_stops(self, client: Client, prepared: Any) -> None:
        """The map page has markers and popups for every stop."""
        map_url = post(client).json()["map_url"]

        page = client.get(map_url.replace("http://testserver", ""))

        assert page.status_code == 200
        assert page["Content-Type"].startswith("text/html")
        body = page.content.decode()
        assert "FIRST STOP" in body and "SECOND STOP" in body
        assert "openstreetmap" in body.lower()

    def test_map_unknown_id(self, client: Client) -> None:
        """An unknown map id returns the error envelope."""
        response = client.get("/api/route/map/doesnotexist/")

        assert response.status_code == 404
        assert response.json()["error"]["code"] == "not_found"


class TestApi:
    """Single scenarios of the API as a whole."""

    def test_openapi_schema(self, client: Client) -> None:
        """The OpenAPI schema is published and describes the route endpoint."""
        response = client.get("/api/openapi.json")

        assert response.status_code == 200
        assert "/api/route/" in response.json()["paths"]
