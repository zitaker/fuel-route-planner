"""Tests for the unified API error format."""

from ninja import NinjaAPI, Schema
from ninja.testing import TestClient

from src.contrib.api.errors import register_exception_handlers
from src.contrib.exceptions import ProjectNotFoundError


class Payload(Schema):
    """Request body used by the test endpoint."""

    value: int


def _client() -> TestClient:
    """Build a throwaway API with endpoints raising different errors."""
    api = NinjaAPI(urls_namespace="test_errors")
    register_exception_handlers(api)

    @api.get("/missing")
    def missing(request):  # type: ignore[no-untyped-def]
        raise ProjectNotFoundError("no such thing")

    @api.get("/crash")
    def crash(request):  # type: ignore[no-untyped-def]
        raise RuntimeError("secret internals")

    @api.post("/validate")
    def validate(request, payload: Payload):  # type: ignore[no-untyped-def]
        return {"ok": True}

    return TestClient(api)


class TestExceptionHandlers:
    """Tests of ``register_exception_handlers``."""

    def test_project_error_uses_envelope(self) -> None:
        """Project exceptions are rendered with their own status and code."""
        response = _client().get("/missing")

        assert response.status_code == 404
        assert response.json() == {
            "error": {"code": "not_found", "message": "no such thing"}
        }

    def test_validation_error_has_details(self) -> None:
        """Request validation errors carry details."""
        response = _client().post("/validate", json={"value": "abc"})

        assert response.status_code == 422
        body = response.json()["error"]
        assert body["code"] == "validation_error"
        assert body["details"]

    def test_unexpected_error_hides_internals(self) -> None:
        """Unexpected exceptions produce a generic 500 response."""
        response = _client().get("/crash")

        assert response.status_code == 500
        assert response.json()["error"]["message"] == "Internal server error"
        assert "secret" not in response.content.decode()
