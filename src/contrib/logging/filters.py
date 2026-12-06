"""Logging filters."""

import logging


class LoggingNoErrorFilter(logging.Filter):
    """Drop ERROR records so they are written to stderr only."""

    def filter(self, record: logging.LogRecord) -> bool:
        """Return False for ERROR records, True otherwise."""
        return record.levelno != logging.ERROR
