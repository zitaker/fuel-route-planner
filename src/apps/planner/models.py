"""Models of the planner app."""

from django.db import models


class RoutePlanner(models.Model):
    """Placeholder without a table: gives the route planner page a place in admin."""

    class Meta:
        """Model options."""

        managed = False
        default_permissions = ()
        verbose_name = "route planner"
        verbose_name_plural = "route planner"
