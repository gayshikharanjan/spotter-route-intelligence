"""End-to-end route weather analysis orchestrator."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from routing.exceptions import WeatherProviderError
from routing.models import RouteAnalysisRecord
from .checkpoints import generate_checkpoints
from .geocoding import geocode_location
from .recommendation import recommend_routes, summarize_route_risk
from .routing_provider import fetch_routes_with_fallback
from .sample_scenarios import run_sample_scenario
from .weather import enrich_checkpoints_with_weather, fetch_forecasts_for_coordinates


def parse_departure_to_utc(departure_date: str, departure_time: str, utc_offset_minutes: int = 0) -> datetime:
    """Convert local date/time strings and browser UTC offset into an aware UTC datetime.

    Note: JS Date.getTimezoneOffset() returns minutes behind UTC (e.g. +300 for UTC-5, -330 for UTC+5:30).
    So UTC = local + timedelta(minutes=utc_offset_minutes).
    """
    naive = datetime.strptime(f"{departure_date} {departure_time}", "%Y-%m-%d %H:%M")
    utc_dt = naive + timedelta(minutes=int(utc_offset_minutes))
    return utc_dt.replace(tzinfo=timezone.utc)


def _persist_analysis_record(result: dict[str, Any]) -> None:
    """Persist compact summary to SQLite without failing the request on DB lock."""
    try:
        rec_id = result.get("recommended_route_id")
        rec_route = next((r for r in result.get("routes", []) if r["route_id"] == rec_id), None)
        RouteAnalysisRecord.objects.create(
            origin=result["origin"]["display_name"][:255],
            destination=result["destination"]["display_name"][:255],
            departure_utc=datetime.fromisoformat(result["departure_utc"]),
            load_weight_lbs=int(result["load_weight_lbs"]),
            interval_miles=int(result["interval_miles"]),
            mode=result["mode"],
            provider_used=result["routing_provider"],
            routes_evaluated=result["routes_returned"],
            suitable_route_found=result["suitable_route_found"],
            recommended_route_name=rec_route["name"] if rec_route else "",
            summary_json={
                "recommendation_status": result["recommendation_status"],
                "warnings": result["warnings"],
            },
        )
    except Exception:
        # Never break user route calculation if audit logging encounters transient issues
        pass


def analyze_trip(validated_data: dict[str, Any]) -> dict[str, Any]:
    """Run complete route generation, checkpoint weather fetch, risk scoring, and recommendation."""
    mode = validated_data.get("mode", "live")
    departure_utc = parse_departure_to_utc(
        validated_data["departure_date"],
        validated_data["departure_time"],
        validated_data.get("utc_offset_minutes", 0),
    )
    load_weight_lbs = float(validated_data["load_weight_lbs"])
    interval_miles = int(validated_data["interval_miles"])

    if mode == "sample":
        result = run_sample_scenario(
            scenario_id=validated_data["scenario_id"],
            departure_utc=departure_utc,
            load_weight_lbs=load_weight_lbs,
            interval_miles=interval_miles,
        )
        _persist_analysis_record(result)
        return result

    origin_geo = geocode_location(validated_data["origin"])
    dest_geo = geocode_location(validated_data["destination"])

    routing_result = fetch_routes_with_fallback(
        origin_lat=origin_geo["lat"],
        origin_lon=origin_geo["lon"],
        dest_lat=dest_geo["lat"],
        dest_lon=dest_geo["lon"],
        max_alternatives=3,
    )

    route_checkpoints: list[tuple[Any, list[dict[str, Any]]]] = []
    all_coords: list[tuple[float, float]] = []

    for candidate in routing_result.routes:
        cps = generate_checkpoints(
            geometry=candidate.geometry,
            total_distance_miles=candidate.distance_miles,
            duration_seconds=candidate.duration_seconds,
            departure_utc=departure_utc,
            interval_miles=interval_miles,
        )
        route_checkpoints.append((candidate, cps))
        for cp in cps:
            all_coords.append((cp["lat"], cp["lon"]))

    weather_error_notice: str | None = None
    try:
        forecasts = fetch_forecasts_for_coordinates(all_coords)
    except WeatherProviderError as exc:
        forecasts = {}
        weather_error_notice = (
            f"Weather provider unavailable ({exc.message}). Checkpoints are flagged as UNAVAILABLE "
            "without fabricated forecasts."
        )

    analyzed_routes: list[dict[str, Any]] = []
    any_unavailable = False

    for candidate, cps in route_checkpoints:
        enriched_cps = enrich_checkpoints_with_weather(
            checkpoints=cps,
            forecasts=forecasts,
            departure_utc=departure_utc,
            load_weight_lbs=load_weight_lbs,
            include_heatmap=True,
        )
        if any(not cp["weather"]["data_available"] for cp in enriched_cps):
            any_unavailable = True

        arrival_utc = departure_utc + timedelta(seconds=candidate.duration_seconds)
        route_dict = {
            **candidate.to_dict(),
            "estimated_arrival_utc": arrival_utc.isoformat(),
            "checkpoints": enriched_cps,
        }
        route_dict["metrics"] = summarize_route_risk(route_dict)
        analyzed_routes.append(route_dict)

    recommendation = recommend_routes(analyzed_routes)
    warnings = list(routing_result.warnings)
    if weather_error_notice:
        warnings.append(weather_error_notice)
    elif any_unavailable:
        warnings.append(
            "One or more checkpoints exceed the Open-Meteo forecast horizon or window; "
            "unavailable intervals are explicitly flagged and excluded from average risk."
        )

    result = {
        "mode": "live",
        "is_sample_data": False,
        "scenario_id": None,
        "scenario_title": None,
        "origin": origin_geo,
        "destination": dest_geo,
        "departure_utc": departure_utc.isoformat(),
        "load_weight_lbs": int(load_weight_lbs),
        "interval_miles": interval_miles,
        "routing_provider": routing_result.provider,
        "weather_provider": "open-meteo",
        "routes_requested": 3,
        "routes_returned": len(recommendation["routes"]),
        "warnings": warnings,
        **recommendation,
    }
    _persist_analysis_record(result)
    return result
