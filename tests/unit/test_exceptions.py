"""Tests for the base project exceptions."""

from src.contrib.exceptions import (
    ErrorCode,
    FuelRouteException,
    ProjectNotFoundError,
    ProjectValidationError,
)


class TestFuelRouteException:
    """Tests of the project exception hierarchy."""

    def test_exception_formats_code_and_message(self) -> None:
        """The string form contains the code and the message."""
        exc = FuelRouteException("boom")

        assert str(exc) == "internal_error: boom"
        assert exc.status_code == 500

    def test_subclasses_define_status_and_code(self) -> None:
        """Subclasses carry their own HTTP status and default code."""
        assert ProjectValidationError("bad").status_code == 422
        assert ProjectValidationError("bad").code == ErrorCode.VALIDATION_ERROR
        assert ProjectNotFoundError("none").status_code == 404

    def test_custom_code_overrides_default(self) -> None:
        """An explicit code wins over the default one."""
        assert FuelRouteException("x", code="custom").code == "custom"
