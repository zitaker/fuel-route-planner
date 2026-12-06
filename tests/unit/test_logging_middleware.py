"""Tests for the request logging middleware."""

import logging

import pytest
from django.http import HttpResponse
from django.test import RequestFactory

from src.contrib.logging.middleware import RequestLoggingMiddleware


class TestRequestLoggingMiddleware:
    """Single scenarios of the request logger."""

    def test_logs_method_path_status_and_time(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A processed request is logged with status and duration."""
        middleware = RequestLoggingMiddleware(lambda request: HttpResponse(status=201))

        with caplog.at_level(logging.INFO, logger="src.contrib.logging.middleware"):
            middleware(RequestFactory().get("/ping/"))

        assert "GET /ping/ -> 201 in" in caplog.text

    def test_logs_unhandled_exception(self, caplog: pytest.LogCaptureFixture) -> None:
        """An unhandled exception is logged as an error."""
        middleware = RequestLoggingMiddleware(lambda request: HttpResponse())

        with caplog.at_level(logging.ERROR, logger="src.contrib.logging.middleware"):
            middleware.process_exception(
                RequestFactory().get("/boom/"), RuntimeError("fail")
            )

        assert "Unhandled exception on GET /boom/" in caplog.text
