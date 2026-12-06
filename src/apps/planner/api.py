"""Endpoints of the route planning API."""

from django.http import HttpRequest, HttpResponse
from ninja import Router

from src.apps.planner.map import render_map
from src.apps.planner.presenters import calculate_route, load_result
from src.apps.planner.schemas import RouteRequest, RouteResponse
from src.contrib.api.errors import ErrorResponse
from src.contrib.exceptions import ProjectNotFoundError
from src.contrib.routing.dto import Point

router = Router(tags=["route"])

ERROR_RESPONSES = {
    404: ErrorResponse,
    422: ErrorResponse,
    429: ErrorResponse,
    500: ErrorResponse,
    502: ErrorResponse,
    503: ErrorResponse,
    504: ErrorResponse,
}


@router.post(
    "/route/",
    response={200: RouteResponse, **ERROR_RESPONSES},
    summary="Plan a route with the cheapest fuel stops",
    url_name="route",
)
def route(request: HttpRequest, payload: RouteRequest) -> RouteResponse:
    """Return the route, optimal fuel stops and the total fuel cost.

    Start and finish are coordinates inside the USA. The vehicle starts with a
    full tank (range 500 miles, 10 mpg); only the purchased fuel is paid for.
    """
    start = Point(lat=payload.start.lat, lon=payload.start.lon)
    finish = Point(lat=payload.finish.lat, lon=payload.finish.lon)
    return calculate_route(request, start, finish)


@router.get(
    "/route/map/{result_id}/",
    response={200: None, 404: ErrorResponse},
    summary="HTML map of a calculated route",
    url_name="route_map",
)
def route_map(request: HttpRequest, result_id: str) -> HttpResponse:
    """Return the HTML map of a route that was calculated recently."""
    result = load_result(result_id)
    if result is None:
        raise ProjectNotFoundError(
            "Route result is unknown or expired; request the route again"
        )
    return HttpResponse(render_map(result), content_type="text/html")
