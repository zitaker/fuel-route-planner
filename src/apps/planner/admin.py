"""Admin page that plans a route and shows the map, stops and total cost."""

from django.contrib import admin
from django.http import HttpRequest
from django.template.response import TemplateResponse

from src.apps.planner.forms import RouteForm
from src.apps.planner.map import render_map
from src.apps.planner.models import RoutePlanner
from src.apps.planner.presenters import calculate_route
from src.contrib.exceptions import FuelRouteException


@admin.register(RoutePlanner)
class RoutePlannerAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    """The route planner: a form instead of a list of objects."""

    def has_module_permission(self, request: HttpRequest) -> bool:
        """Show the page to every active staff user."""
        return request.user.is_active and request.user.is_staff

    def has_view_permission(self, request: HttpRequest, obj: object = None) -> bool:
        """Allow every active staff user to open the page."""
        return self.has_module_permission(request)

    def has_add_permission(self, request: HttpRequest) -> bool:
        """The model has no rows."""
        return False

    def has_change_permission(self, request: HttpRequest, obj: object = None) -> bool:
        """The model has no rows."""
        return False

    def has_delete_permission(self, request: HttpRequest, obj: object = None) -> bool:
        """The model has no rows."""
        return False

    def changelist_view(
        self, request: HttpRequest, extra_context: dict[str, object] | None = None
    ) -> TemplateResponse:
        """Show the form and, after a valid submit, the planned route."""
        form = RouteForm(request.POST or None)
        context: dict[str, object] = {
            **self.admin_site.each_context(request),
            "title": "Route planner",
            "opts": self.model._meta,
            "form": form,
        }
        if request.method == "POST" and form.is_valid():
            try:
                result = calculate_route(request, form.start(), form.finish())
            except FuelRouteException as exc:
                form.add_error(None, exc.message)
            else:
                context["result"] = result
                context["map_html"] = render_map(result)
        return TemplateResponse(request, "admin/planner/route_planner.html", context)
