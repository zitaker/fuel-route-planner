"""Database models of the fuel app."""

from django.db import models


class CityLocation(models.Model):
    """Coordinates of a (city, state) pair; works as a geocoding cache."""

    city_key = models.CharField(max_length=100)
    state = models.CharField(max_length=2)
    lat = models.FloatField()
    lon = models.FloatField()
    source = models.CharField(max_length=16)

    class Meta:
        """Model options."""

        constraints = [
            models.UniqueConstraint(
                fields=["city_key", "state"], name="unique_city_location"
            )
        ]

    def __str__(self) -> str:
        """Return a readable representation."""
        return f"{self.city_key}, {self.state}"


class FuelStation(models.Model):
    """Fuel station with its lowest known retail price."""

    opis_id = models.PositiveIntegerField(unique=True)
    name = models.CharField(max_length=100)
    address = models.CharField(max_length=200)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=2, db_index=True)
    price = models.DecimalField(max_digits=10, decimal_places=8)
    lat = models.FloatField()
    lon = models.FloatField()

    class Meta:
        """Model options."""

        ordering = ["opis_id"]

    def __str__(self) -> str:
        """Return a readable representation."""
        return f"{self.name} ({self.city}, {self.state})"
