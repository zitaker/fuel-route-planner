"""Admin registration of the fuel models."""

from django.contrib import admin

from src.apps.fuel.models import CityLocation, FuelStation


@admin.register(FuelStation)
class FuelStationAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    """Admin for fuel stations."""

    list_display = ("opis_id", "name", "city", "state", "price")
    search_fields = ("name", "city", "address")
    list_filter = ("state",)


@admin.register(CityLocation)
class CityLocationAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    """Admin for cached city coordinates."""

    list_display = ("city_key", "state", "lat", "lon", "source")
    search_fields = ("city_key",)
    list_filter = ("state", "source")
