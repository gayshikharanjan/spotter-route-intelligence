"""REST API views for Spotter Route Intelligence."""

from datetime import datetime, timezone
from django.conf import settings
from django.db import connection
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .serializers import (
    AnalyzeRequestSerializer,
    GeocodeRequestSerializer,
    RecommendRequestSerializer,
    RoutesRequestSerializer,
    WeatherRequestSerializer,
)
from .services.analyzer import analyze_trip
from .services.geocoding import geocode_location
from .services.recommendation import recommend_routes
from .services.risk_engine import assess_weather_risk
from .services.routing_provider import fetch_routes_with_fallback
from .services.sample_scenarios import list_sample_scenarios
from .services.weather import fetch_forecasts_for_coordinates, lookup_forecast_at_time


@api_view(["GET"])
def health_view(request):
    """Return service health, provider configuration status, and DB connectivity."""
    db_ok = True
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        db_ok = False

    ors_configured = bool(settings.ORS_API_KEY)
    routing_mode = "openrouteservice" if ors_configured else (
        "osrm_fallback" if settings.ENABLE_OSRM_FALLBACK else "unconfigured"
    )

    return Response(
        {
            "status": "ok" if db_ok else "degraded",
            "service": "Spotter Route Intelligence API",
            "database": "connected" if db_ok else "error",
            "providers": {
                "geocoding": "nominatim",
                "routing": routing_mode,
                "ors_api_key_configured": ors_configured,
                "osrm_fallback_enabled": settings.ENABLE_OSRM_FALLBACK,
                "weather": "open-meteo",
            },
            "server_time_utc": datetime.now(timezone.utc).isoformat(),
        },
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
def samples_list_view(request):
    """List available sample demonstration scenarios."""
    return Response({"scenarios": list_sample_scenarios()}, status=status.HTTP_200_OK)


@api_view(["POST"])
def geocode_view(request):
    """Resolve a city/address string or coordinates via Nominatim."""
    serializer = GeocodeRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    result = geocode_location(serializer.validated_data["query"])
    return Response(result, status=status.HTTP_200_OK)


@api_view(["POST"])
def routes_view(request):
    """Generate up to 3 alternative driving routes between coordinates."""
    serializer = RoutesRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    result = fetch_routes_with_fallback(
        origin_lat=data["origin_lat"],
        origin_lon=data["origin_lon"],
        dest_lat=data["dest_lat"],
        dest_lon=data["dest_lon"],
        max_alternatives=data["max_alternatives"],
    )
    return Response(
        {
            "provider": result.provider,
            "cached": result.cached,
            "warnings": result.warnings,
            "routes_returned": len(result.routes),
            "routes": [r.to_dict() for r in result.routes],
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
def weather_view(request):
    """Fetch Open-Meteo checkpoint forecasts and calculate risk assessments."""
    serializer = WeatherRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    checkpoints = serializer.validated_data["checkpoints"]
    load_weight_lbs = serializer.validated_data["load_weight_lbs"]

    coords = [(cp["lat"], cp["lon"]) for cp in checkpoints]
    forecasts = fetch_forecasts_for_coordinates(coords)

    results = []
    for idx, cp in enumerate(checkpoints, start=1):
        key = f"{cp['lat']:.2f},{cp['lon']:.2f}"
        forecast = forecasts.get(key)
        weather = lookup_forecast_at_time(forecast, cp["eta_utc"])
        risk = assess_weather_risk(
            weather["wind_mph"] if weather["data_available"] else None,
            weather["rain_in_hr"] if weather["data_available"] else None,
            weather["snow_in_hr"] if weather["data_available"] else None,
            load_weight_lbs,
        )
        results.append(
            {
                "checkpoint_number": idx,
                "lat": cp["lat"],
                "lon": cp["lon"],
                "eta_utc": cp["eta_utc"].isoformat(),
                "weather": weather,
                "risk": risk.to_dict(),
            }
        )

    return Response(
        {"provider": "open-meteo", "load_weight_lbs": load_weight_lbs, "checkpoints": results},
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
def analyze_view(request):
    """Full end-to-end route generation, weather analysis, risk scoring, and recommendation."""
    serializer = AnalyzeRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    result = analyze_trip(serializer.validated_data)
    return Response(result, status=status.HTTP_200_OK)


@api_view(["POST"])
def recommend_view(request):
    """Rank analyzed routes and select the safest option."""
    serializer = RecommendRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    result = recommend_routes(serializer.validated_data["routes"])
    return Response(result, status=status.HTTP_200_OK)
