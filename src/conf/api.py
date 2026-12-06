"""API instance of the project."""

from ninja import NinjaAPI

from src.apps.planner.api import router
from src.contrib.api.errors import register_exception_handlers

api = NinjaAPI(
    title="Fuel Route Planner",
    version="1.0.0",
    description="Route across the USA with cost-optimal fuel stops.",
    docs_url="/",
)
register_exception_handlers(api)
api.add_router("", router)
