"""Smoke test for the standard Django admin."""

import pytest
from django.test import Client


class TestAdmin:
    """Single scenarios of the admin site."""

    @pytest.mark.django_db
    def test_admin_login_page_is_available(self) -> None:
        """The admin login page responds with 200."""
        response = Client().get("/admin/login/")

        assert response.status_code == 200
