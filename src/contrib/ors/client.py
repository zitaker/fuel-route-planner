"""Factory of the OpenRouteService client and call helper that wraps errors."""

# openrouteservice 2.4.0 fails to import on Python 3.13 unless
# ``importlib.metadata`` has been imported before it.
import importlib.metadata  # noqa: F401, I001
import logging
import time
from collections.abc import Callable
from typing import Any

import openrouteservice
from django.conf import settings
from openrouteservice import directions
from openrouteservice import exceptions as ors_exceptions
from openrouteservice import geocode

from src.contrib.ors.exceptions import (
    OrsApiError,
    OrsConfigurationError,
    OrsQuotaError,
    OrsTimeoutError,
)

__all__ = ["call_ors", "directions", "geocode", "get_ors_client"]

logger = logging.getLogger(__name__)

HTTP_TOO_MANY_REQUESTS = 429


def get_ors_client() -> Any:
    """Create an OpenRouteService client from the project settings.

    Returns:
        Configured ``openrouteservice.Client``.

    Raises:
        OrsConfigurationError: If ``ORS_API_KEY`` is empty.

    """
    if not settings.ORS_API_KEY:
        raise OrsConfigurationError("ORS_API_KEY is not configured")
    return openrouteservice.Client(
        key=settings.ORS_API_KEY,
        base_url=settings.ORS_BASE_URL,
        timeout=settings.ORS_TIMEOUT,
        retry_over_query_limit=False,
    )


def call_ors[T](name: str, func: Callable[..., T], *args: Any, **kwargs: Any) -> T:
    """Call an openrouteservice function, log it and wrap library errors.

    Args:
        name: Short operation name used in logs (never contains secrets).
        func: Library function, called with the client as the first argument.
        *args: Positional arguments passed after the client.
        **kwargs: Keyword arguments passed to the function.

    Returns:
        Whatever the library function returns.

    Raises:
        OrsQuotaError: If the rate limit or quota is exceeded.
        OrsTimeoutError: If the request timed out.
        OrsApiError: For any other library or transport error.

    """
    client = get_ors_client()
    started = time.perf_counter()
    try:
        result = func(client, *args, **kwargs)
    except ors_exceptions.Timeout as exc:
        raise OrsTimeoutError(f"{name} timed out") from exc
    except ors_exceptions.ApiError as exc:
        if exc.status == HTTP_TOO_MANY_REQUESTS or isinstance(
            exc, ors_exceptions._OverQueryLimit
        ):
            raise OrsQuotaError(f"{name}: quota exceeded") from exc
        raise OrsApiError(f"{name} failed: {exc}") from exc
    except (ors_exceptions.HTTPError, ors_exceptions.ValidationError) as exc:
        raise OrsApiError(f"{name} failed: {exc}") from exc
    finally:
        logger.info(
            "ORS call %s took %.0f ms",
            name,
            (time.perf_counter() - started) * 1000,
        )
    return result
