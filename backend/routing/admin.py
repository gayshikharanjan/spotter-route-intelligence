"""Django admin registration for route analysis history."""

from django.contrib import admin
from .models import RouteAnalysisRecord


@admin.register(RouteAnalysisRecord)
class RouteAnalysisRecordAdmin(admin.ModelAdmin):
    list_display = (
        "origin",
        "destination",
        "mode",
        "provider_used",
        "load_weight_lbs",
        "interval_miles",
        "suitable_route_found",
        "recommended_route_name",
        "created_at",
    )
    list_filter = ("mode", "suitable_route_found", "interval_miles")
    search_fields = ("origin", "destination", "recommended_route_name")
