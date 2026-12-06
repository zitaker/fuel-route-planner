"""Shared pytest fixtures."""

from typing import Any

import pytest
from django.core.cache import cache


@pytest.fixture(autouse=True)
def _isolated_settings(settings: Any) -> None:
    """Use a fake ORS key and an in-memory cache so no test touches the network."""
    settings.ORS_API_KEY = "test-key"
    settings.CACHES = {
        "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}
    }
    cache.clear()
