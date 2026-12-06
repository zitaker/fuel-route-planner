"""Tests of the Django admin, including the route planner page."""

from typing import Any

import pytest
from django.contrib.auth.models import User
from django.test import Client

from tests.factories import DirectionsResponseData, StationRowData, straight_route

pytestmark = pytest.mark.django_db

PLANNER_URL = "/admin/planner/routeplanner/"
FORM = {
    "start_lat": 40.0,
    "start_lon": -100.0,
    "finish_lat": 40.0,
    "finish_lon": -85.0,
}


@pytest.fixture
def admin_client(client: Client) -> Client:
    """Return a client logged in as a superuser."""
    User.objects.create_superuser("admin", password="admin")
    client.login(username="admin", password="admin")
    return client


class TestRoutePlannerPage:
    """Tests of the route planner admin page."""

    def test_planner_page_requires_login(self, client: Client) -> None:
        """Anonymous users are redirected to the login page."""
        response = client.get(PLANNER_URL)

        assert response.status_code == 302
        assert "/admin/login/" in response["Location"]

    def test_planner_page_shows_form(self, admin_client: Client) -> None:
        """The page with the empty form is available in the admin."""
        response = admin_client.get(PLANNER_URL)

        assert response.status_code == 200
        assert b"Plan route" in response.content

    def test_planner_shows_stops_cost_and_map(
        self, admin_client: Client, ors_directions: Any
    ) -> None:
        """A valid form shows the totals, every stop and the map."""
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

        response = admin_client.post(PLANNER_URL, FORM)

        assert response.status_code == 200
        html = response.content.decode()
        assert "FIRST STOP" in html
        assert "SECOND STOP" in html
        assert "Total fuel cost" in html
        assert "srcdoc=" in html
        assert "/api/route/map/" in html

    def test_planner_shows_project_errors(self, admin_client: Client) -> None:
        """A point outside the USA is reported on the form."""
        response = admin_client.post(PLANNER_URL, {**FORM, "start_lat": 51.5})

        assert response.status_code == 200
        assert b"outside the USA" in response.content

    def test_planner_validates_the_form(self, admin_client: Client) -> None:
        """Out-of-range coordinates never reach the planner."""
        response = admin_client.post(PLANNER_URL, {**FORM, "start_lat": 200})

        assert response.status_code == 200
        assert b"errorlist" in response.content


class TestAdmin:
    """Single scenarios of the admin site."""

    def test_admin_login_page_is_available(self, client: Client) -> None:
        """The admin login page responds with 200."""
        assert client.get("/admin/login/").status_code == 200

    def test_planner_is_listed_on_admin_index(self, admin_client: Client) -> None:
        """The route planner is linked from the admin start page."""
        assert PLANNER_URL.encode() in admin_client.get("/admin/").content
