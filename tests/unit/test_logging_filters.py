"""Tests for logging filters."""

import logging

from src.contrib.logging.filters import LoggingNoErrorFilter


def _record(level: int) -> logging.LogRecord:
    """Build a log record of the given level."""
    return logging.LogRecord("test", level, __file__, 1, "message", None, None)


class TestLoggingNoErrorFilter:
    """Tests of ``LoggingNoErrorFilter.filter``."""

    def test_error_records_are_dropped(self) -> None:
        """ERROR records are filtered out of the stdout stream."""
        assert LoggingNoErrorFilter().filter(_record(logging.ERROR)) is False

    def test_other_records_are_kept(self) -> None:
        """Records below ERROR pass the filter."""
        assert LoggingNoErrorFilter().filter(_record(logging.INFO)) is True
