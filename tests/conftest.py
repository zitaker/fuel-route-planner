"""Shared pytest fixtures."""

from typing import Any

import pytest
from django.core.cache import cache
from pytest_mock import MockerFixture

from tests.factories import GeocodeResponseData


@pytest.fixture(autouse=True)
def _isolated_settings(settings: Any) -> None:
    """Use a fake ORS key and an in-memory cache so no test touches the network."""
    settings.ORS_API_KEY = "test-key"
    settings.CACHES = {
        "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}
    }
    cache.clear()


@pytest.fixture
def ors_geocode(mocker: MockerFixture) -> Any:
    """Patch the ORS geocoding call and return the mock.

    Set ``ors_geocode.return_value = GeocodeResponseData(...).to_payload()``.
    """
    mock = mocker.patch("src.contrib.geocoding.services.geocode.pelias_search")
    mock.return_value = GeocodeResponseData().to_payload()
    return mock
