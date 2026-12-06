"""Tests for the OpenRouteService call wrapper."""

from typing import Any

import pytest
from openrouteservice import exceptions as lib
from pytest_mock import MockerFixture

from src.contrib.ors.client import call_ors, get_ors_client
from src.contrib.ors.exceptions import (
    OrsApiError,
    OrsConfigurationError,
    OrsQuotaError,
    OrsTimeoutError,
)


class TestCallOrs:
    """Tests of ``call_ors``."""

    def test_call_returns_library_result(self) -> None:
        """The result of the library function is returned as is."""
        assert call_ors("op", lambda client, x: x * 2, 21) == 42

    @pytest.mark.parametrize(
        ("raised", "expected"),
        [
            (lib.Timeout(), OrsTimeoutError),
            (lib.ApiError(429, "slow down"), OrsQuotaError),
            (lib.ApiError(500, "boom"), OrsApiError),
            (lib.HTTPError(503), OrsApiError),
            (lib.ValidationError("bad"), OrsApiError),
        ],
    )
    def test_library_errors_are_wrapped(
        self, mocker: MockerFixture, raised: Exception, expected: type[Exception]
    ) -> None:
        """Library exceptions become project exceptions."""
        func = mocker.Mock(side_effect=raised)

        with pytest.raises(expected):
            call_ors("op", func)

    def test_api_key_is_not_logged(self, caplog: pytest.LogCaptureFixture) -> None:
        """Log lines never contain the API key."""
        with caplog.at_level("INFO"):
            call_ors("op", lambda client: None)

        assert "test-key" not in caplog.text


class TestOrsClient:
    """Single scenarios of the client factory."""

    def test_client_requires_api_key(self, settings: Any) -> None:
        """An empty key is a configuration error."""
        settings.ORS_API_KEY = ""

        with pytest.raises(OrsConfigurationError):
            get_ors_client()
