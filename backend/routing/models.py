"""Database models for storing route analysis history in SQLite."""

from django.db import models


class RouteAnalysisRecord(models.Model):
    """Audit log of completed route weather risk analyses."""

    origin = models.CharField(max_length=255)
    destination = models.CharField(max_length=255)
    departure_utc = models.DateTimeField()
    load_weight_lbs = models.PositiveIntegerField()
    interval_miles = models.PositiveSmallIntegerField()
    mode = models.CharField(max_length=20, default="live")
    provider_used = models.CharField(max_length=64, blank=True, default="")
    routes_evaluated = models.PositiveSmallIntegerField(default=0)
    suitable_route_found = models.BooleanField(default=True)
    recommended_route_name = models.CharField(max_length=255, blank=True, default="")
    summary_json = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.origin} -> {self.destination} ({self.mode})"
