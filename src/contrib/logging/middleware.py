"""Middleware that logs request duration and unhandled exceptions."""

import logging
import time
from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware:
    """Log method, path, status and processing time of every request."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """Process the request and log how long it took."""
        started = time.perf_counter()
        response = self.get_response(request)
        elapsed_ms = (time.perf_counter() - started) * 1000
        logger.info(
            "%s %s -> %s in %.1f ms",
            request.method,
            request.path,
            response.status_code,
            elapsed_ms,
        )
        return response

    def process_exception(self, request: HttpRequest, exception: Exception) -> None:
        """Log an unhandled exception and let Django handle it as usual."""
        logger.error(
            "Unhandled exception on %s %s: %r",
            request.method,
            request.path,
            exception,
            exc_info=exception,
        )
