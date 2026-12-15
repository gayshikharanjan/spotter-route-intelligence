"""Realistic deterministic sample scenarios for offline QA and demonstration mode."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from .checkpoints import generate_checkpoints
from .recommendation import recommend_routes, summarize_route_risk
from .risk_engine import assess_weather_risk

# Each scenario defines real US city coordinates, multi-waypoint polylines, and
# weather profile functions keyed by route_id and progress/hour offset.

SCENARIO_DEFINITIONS: dict[str, dict[str, Any]] = {
    "normal_weather": {
        "id": "normal_weather",
        "title": "Normal Weather — Clear Freight Corridor",
        "category": "Baseline",
        "description": "Calm wind and dry pavement across three Midwest highway routes; compares average risk and travel time.",
        "origin": "Chicago, IL",
        "destination": "Indianapolis, IN",
        "origin_coords": [41.8781, -87.6298],
        "destination_coords": [39.7684, -86.1581],
        "default_load_lbs": 34000,
        "default_interval_miles": 25,
        "routes": [
            {
                "route_id": "route-1",
                "route_index": 0,
                "name": "Route A",
                "summary": "via I-65 S (Primary Freight Corridor)",
                "distance_miles": 184.0,
                "duration_seconds": 10800,
                "geometry": [
                    [41.8781, -87.6298],
                    [41.5912, -87.3464],
                    [41.1086, -87.1520],
                    [40.4259, -86.9081],
                    [40.0450, -86.4710],
                    [39.7684, -86.1581],
                ],
                "weather_profile": {"wind_base": 12.0, "wind_peak": 18.0, "rain_peak": 0.02, "snow_peak": 0.0},
            },
            {
                "route_id": "route-2",
                "route_index": 1,
                "name": "Route B",
                "summary": "via I-57 S & I-74 E",
                "distance_miles": 212.0,
                "duration_seconds": 12420,
                "geometry": [
                    [41.8781, -87.6298],
                    [41.1200, -87.8611],
                    [40.1164, -88.2434],
                    [40.1245, -87.6300],
                    [40.0411, -86.8900],
                    [39.7684, -86.1581],
                ],
                "weather_profile": {"wind_base": 14.0, "wind_peak": 21.0, "rain_peak": 0.05, "snow_peak": 0.0},
            },
            {
                "route_id": "route-3",
                "route_index": 2,
                "name": "Route C",
                "summary": "via US-30 E & US-31 S",
                "distance_miles": 198.0,
                "duration_seconds": 12900,
                "geometry": [
                    [41.8781, -87.6298],
                    [41.4731, -87.0611],
                    [41.3456, -86.3100],
                    [40.7545, -86.3600],
                    [40.4864, -86.1336],
                    [39.7684, -86.1581],
                ],
                "weather_profile": {"wind_base": 10.0, "wind_peak": 26.0, "rain_peak": 0.08, "snow_peak": 0.0},
            },
        ],
    },
    "high_wind": {
        "id": "high_wind",
        "title": "High Crosswind Corridor (Wyoming Plains)",
        "category": "High Wind",
        "description": "38-43 mph crosswinds impact I-25 north; eastern highway detour avoids sustained HIGH wind exposure.",
        "origin": "Cheyenne, WY",
        "destination": "Rapid City, SD",
        "origin_coords": [41.1400, -104.8202],
        "destination_coords": [44.0805, -103.2310],
        "default_load_lbs": 32000,
        "default_interval_miles": 25,
        "routes": [
            {
                "route_id": "route-1",
                "route_index": 0,
                "name": "Route A",
                "summary": "via I-25 N & US-18 E (Exposed Ridge)",
                "distance_miles": 288.0,
                "duration_seconds": 16500,
                "geometry": [
                    [41.1400, -104.8202],
                    [42.0561, -104.9520],
                    [42.7569, -105.3820],
                    [43.4280, -104.2120],
                    [43.7810, -103.5980],
                    [44.0805, -103.2310],
                ],
                "weather_profile": {"wind_base": 29.0, "wind_peak": 43.0, "rain_peak": 0.04, "snow_peak": 0.0},
            },
            {
                "route_id": "route-2",
                "route_index": 1,
                "name": "Route B",
                "summary": "via US-85 N (Sheltered Valley Alternate)",
                "distance_miles": 298.0,
                "duration_seconds": 17640,
                "geometry": [
                    [41.1400, -104.8202],
                    [41.7600, -104.3500],
                    [42.7520, -104.4510],
                    [43.5410, -104.0100],
                    [43.9100, -103.4200],
                    [44.0805, -103.2310],
                ],
                "weather_profile": {"wind_base": 18.0, "wind_peak": 24.0, "rain_peak": 0.02, "snow_peak": 0.0},
            },
            {
                "route_id": "route-3",
                "route_index": 2,
                "name": "Route C",
                "summary": "via NE-71 N & US-385 N",
                "distance_miles": 318.0,
                "duration_seconds": 18900,
                "geometry": [
                    [41.1400, -104.8202],
                    [41.2300, -103.9800],
                    [42.1500, -103.6700],
                    [43.1800, -103.4800],
                    [44.0805, -103.2310],
                ],
                "weather_profile": {"wind_base": 22.0, "wind_peak": 32.0, "rain_peak": 0.05, "snow_peak": 0.0},
            },
        ],
    },
    "heavy_rainfall": {
        "id": "heavy_rainfall",
        "title": "Heavy Rainfall & Flash Flood Squall",
        "category": "Heavy Rain",
        "description": "Intense convective rain (0.75-1.10 in/hr) triggers SEVERE and NO TRAVEL alerts on I-30; southern alternate avoids the storm core.",
        "origin": "Dallas, TX",
        "destination": "Little Rock, AR",
        "origin_coords": [32.7767, -96.7970],
        "destination_coords": [34.7465, -92.2896],
        "default_load_lbs": 36000,
        "default_interval_miles": 25,
        "routes": [
            {
                "route_id": "route-1",
                "route_index": 0,
                "name": "Route A",
                "summary": "via I-30 E (Direct Storm Core)",
                "distance_miles": 318.0,
                "duration_seconds": 17100,
                "geometry": [
                    [32.7767, -96.7970],
                    [33.1380, -95.6010],
                    [33.4251, -94.0477],
                    [34.1200, -93.0500],
                    [34.7465, -92.2896],
                ],
                "weather_profile": {"wind_base": 20.0, "wind_peak": 33.0, "rain_peak": 1.08, "snow_peak": 0.0},
            },
            {
                "route_id": "route-2",
                "route_index": 1,
                "name": "Route B",
                "summary": "via I-20 E & US-167 N",
                "distance_miles": 356.0,
                "duration_seconds": 19800,
                "geometry": [
                    [32.7767, -96.7970],
                    [32.5007, -94.7405],
                    [32.5252, -93.7502],
                    [33.2100, -92.6600],
                    [34.2200, -92.0000],
                    [34.7465, -92.2896],
                ],
                "weather_profile": {"wind_base": 14.0, "wind_peak": 22.0, "rain_peak": 0.22, "snow_peak": 0.0},
            },
            {
                "route_id": "route-3",
                "route_index": 2,
                "name": "Route C",
                "summary": "via US-75 N & I-40 E",
                "distance_miles": 374.0,
                "duration_seconds": 21100,
                "geometry": [
                    [32.7767, -96.7970],
                    [33.9900, -96.3900],
                    [34.9300, -95.7700],
                    [35.3859, -94.3985],
                    [35.0800, -93.1300],
                    [34.7465, -92.2896],
                ],
                "weather_profile": {"wind_base": 18.0, "wind_peak": 28.0, "rain_peak": 0.42, "snow_peak": 0.0},
            },
        ],
    },
    "heavy_snowfall": {
        "id": "heavy_snowfall",
        "title": "Lake-Effect Heavy Snowfall",
        "category": "Heavy Snow",
        "description": "Heavy lake-effect snow bands along I-90 produce >2.1 in/hr accumulation; inland route reduces snow risk from SEVERE to MODERATE.",
        "origin": "Buffalo, NY",
        "destination": "Cleveland, OH",
        "origin_coords": [42.8864, -78.8784],
        "destination_coords": [41.4993, -81.6944],
        "default_load_lbs": 28000,
        "default_interval_miles": 25,
        "routes": [
            {
                "route_id": "route-1",
                "route_index": 0,
                "name": "Route A",
                "summary": "via I-90 W (Lakeshore Snowband)",
                "distance_miles": 189.0,
                "duration_seconds": 10620,
                "geometry": [
                    [42.8864, -78.8784],
                    [42.4400, -79.3300],
                    [42.1292, -80.0851],
                    [41.8600, -80.7800],
                    [41.4993, -81.6944],
                ],
                "weather_profile": {"wind_base": 24.0, "wind_peak": 36.0, "rain_peak": 0.0, "snow_peak": 2.45},
            },
            {
                "route_id": "route-2",
                "route_index": 1,
                "name": "Route B",
                "summary": "via I-86 W & I-79 S & I-76 W (Inland Bypass)",
                "distance_miles": 236.0,
                "duration_seconds": 13920,
                "geometry": [
                    [42.8864, -78.8784],
                    [42.1000, -79.2400],
                    [41.6400, -80.1500],
                    [41.1000, -80.6500],
                    [41.4993, -81.6944],
                ],
                "weather_profile": {"wind_base": 16.0, "wind_peak": 23.0, "rain_peak": 0.0, "snow_peak": 0.85},
            },
            {
                "route_id": "route-3",
                "route_index": 2,
                "name": "Route C",
                "summary": "via US-20 W & US-6 W",
                "distance_miles": 205.0,
                "duration_seconds": 12800,
                "geometry": [
                    [42.8864, -78.8784],
                    [42.4400, -79.2200],
                    [41.9400, -80.1200],
                    [41.5800, -81.1400],
                    [41.4993, -81.6944],
                ],
                "weather_profile": {"wind_base": 21.0, "wind_peak": 31.0, "rain_peak": 0.0, "snow_peak": 1.65},
            },
        ],
    },
    "heavy_truck_load": {
        "id": "heavy_truck_load",
        "title": "Heavy Truck Load Escalation (>40,000 lb)",
        "category": "Load Rules",
        "description": "44,500 lb freight triggers load-weight wind escalation: 39 mph gusts on Route A upgrade from HIGH to SEVERE.",
        "origin": "Denver, CO",
        "destination": "North Platte, NE",
        "origin_coords": [39.7392, -104.9903],
        "destination_coords": [41.1239, -100.7654],
        "default_load_lbs": 44500,
        "default_interval_miles": 25,
        "routes": [
            {
                "route_id": "route-1",
                "route_index": 0,
                "name": "Route A",
                "summary": "via I-76 E & I-80 E (High Plains Gusts)",
                "distance_miles": 266.0,
                "duration_seconds": 14400,
                "geometry": [
                    [39.7392, -104.9903],
                    [40.2500, -103.8000],
                    [40.6250, -103.2077],
                    [40.9800, -102.2500],
                    [41.1239, -100.7654],
                ],
                "weather_profile": {"wind_base": 27.0, "wind_peak": 39.0, "rain_peak": 0.05, "snow_peak": 0.0},
            },
            {
                "route_id": "route-2",
                "route_index": 1,
                "name": "Route B",
                "summary": "via US-36 E & US-83 N",
                "distance_miles": 289.0,
                "duration_seconds": 16800,
                "geometry": [
                    [39.7392, -104.9903],
                    [39.7500, -103.2000],
                    [39.9600, -101.5300],
                    [40.5500, -100.6200],
                    [41.1239, -100.7654],
                ],
                "weather_profile": {"wind_base": 19.0, "wind_peak": 29.0, "rain_peak": 0.03, "snow_peak": 0.0},
            },
        ],
    },
    "no_travel_all": {
        "id": "no_travel_all",
        "title": "NO TRAVEL Conditions Across All Routes",
        "category": "Safety Stop",
        "description": "58 mph blizzard gusts and 3.3 in/hr snowfall make every corridor unsafe; engine refuses to recommend any route.",
        "origin": "Fargo, ND",
        "destination": "Bismarck, ND",
        "origin_coords": [46.8772, -96.7898],
        "destination_coords": [46.8083, -100.7837],
        "default_load_lbs": 38000,
        "default_interval_miles": 25,
        "routes": [
            {
                "route_id": "route-1",
                "route_index": 0,
                "name": "Route A",
                "summary": "via I-94 W",
                "distance_miles": 196.0,
                "duration_seconds": 10800,
                "geometry": [
                    [46.8772, -96.7898],
                    [46.9200, -98.0000],
                    [46.9105, -98.7084],
                    [46.8500, -99.7800],
                    [46.8083, -100.7837],
                ],
                "weather_profile": {"wind_base": 46.0, "wind_peak": 58.0, "rain_peak": 0.0, "snow_peak": 3.30},
            },
            {
                "route_id": "route-2",
                "route_index": 1,
                "name": "Route B",
                "summary": "via US-2 W & US-83 S",
                "distance_miles": 272.0,
                "duration_seconds": 15900,
                "geometry": [
                    [46.8772, -96.7898],
                    [47.9253, -97.0329],
                    [48.1100, -98.8600],
                    [47.7600, -100.9000],
                    [46.8083, -100.7837],
                ],
                "weather_profile": {"wind_base": 42.0, "wind_peak": 52.0, "rain_peak": 0.0, "snow_peak": 2.60},
            },
            {
                "route_id": "route-3",
                "route_index": 2,
                "name": "Route C",
                "summary": "via ND-13 W & US-83 N",
                "distance_miles": 238.0,
                "duration_seconds": 14400,
                "geometry": [
                    [46.8772, -96.7898],
                    [46.2600, -97.6800],
                    [46.1200, -99.1000],
                    [46.2700, -100.2400],
                    [46.8083, -100.7837],
                ],
                "weather_profile": {"wind_base": 38.0, "wind_peak": 48.0, "rain_peak": 0.0, "snow_peak": 3.10},
            },
        ],
    },
    "interval_resolution": {
        "id": "interval_resolution",
        "title": "Checkpoint Interval Resolution (10 vs 25 vs 50 mi)",
        "category": "Interval Sensitivity",
        "description": "Localized severe storm cell around mile 85 demonstrates how 10-mile checkpoints capture micro-corridor hazards missed at 50 miles.",
        "origin": "Kansas City, MO",
        "destination": "Des Moines, IA",
        "origin_coords": [39.0997, -94.5786],
        "destination_coords": [41.5868, -93.6250],
        "default_load_lbs": 35000,
        "default_interval_miles": 10,
        "routes": [
            {
                "route_id": "route-1",
                "route_index": 0,
                "name": "Route A",
                "summary": "via I-35 N (Localized Microburst at Mile 85)",
                "distance_miles": 194.0,
                "duration_seconds": 10500,
                "geometry": [
                    [39.0997, -94.5786],
                    [39.7700, -94.2300],
                    [40.4200, -93.9300],
                    [41.0300, -93.7700],
                    [41.5868, -93.6250],
                ],
                "weather_profile": {
                    "wind_base": 15.0,
                    "wind_peak": 47.0,
                    "rain_peak": 0.62,
                    "snow_peak": 0.0,
                    "localized_center": 0.44,
                    "localized_width": 0.08,
                },
            },
            {
                "route_id": "route-2",
                "route_index": 1,
                "name": "Route B",
                "summary": "via I-29 N & I-80 E",
                "distance_miles": 248.0,
                "duration_seconds": 13500,
                "geometry": [
                    [39.0997, -94.5786],
                    [39.7675, -94.8466],
                    [40.7500, -95.4800],
                    [41.4200, -94.7500],
                    [41.5868, -93.6250],
                ],
                "weather_profile": {"wind_base": 16.0, "wind_peak": 23.0, "rain_peak": 0.08, "snow_peak": 0.0},
            },
        ],
    },
    "multi_route_tiebreak": {
        "id": "multi_route_tiebreak",
        "title": "Multi-Route Ranking & Forecast Horizon Demo",
        "category": "Ranking & Horizon",
        "description": "Demonstrates lexicographic tie-breaking across 3 routes and marks forecast slots beyond +40h as unavailable.",
        "origin": "Atlanta, GA",
        "destination": "Nashville, TN",
        "origin_coords": [33.7490, -84.3880],
        "destination_coords": [36.1627, -86.7816],
        "default_load_lbs": 31000,
        "default_interval_miles": 25,
        "forecast_horizon_hours": 40,
        "routes": [
            {
                "route_id": "route-1",
                "route_index": 0,
                "name": "Route A",
                "summary": "via I-75 N & I-24 W (Fastest, 1 Severe Segment)",
                "distance_miles": 249.0,
                "duration_seconds": 13800,
                "geometry": [
                    [33.7490, -84.3880],
                    [34.2500, -84.8000],
                    [35.0456, -85.3097],
                    [35.8456, -86.3903],
                    [36.1627, -86.7816],
                ],
                "weather_profile": {"wind_base": 20.0, "wind_peak": 32.0, "rain_peak": 0.65, "snow_peak": 0.0},
            },
            {
                "route_id": "route-2",
                "route_index": 1,
                "name": "Route B",
                "summary": "via I-20 W & I-65 N (0 Severe, Lower Avg Risk)",
                "distance_miles": 312.0,
                "duration_seconds": 17400,
                "geometry": [
                    [33.7490, -84.3880],
                    [33.6500, -85.8300],
                    [33.5186, -86.8104],
                    [34.7304, -86.5861],
                    [36.1627, -86.7816],
                ],
                "weather_profile": {"wind_base": 14.0, "wind_peak": 27.0, "rain_peak": 0.28, "snow_peak": 0.0},
            },
            {
                "route_id": "route-3",
                "route_index": 2,
                "name": "Route C",
                "summary": "via US-27 N & I-40 W (0 Severe, Higher Avg Risk)",
                "distance_miles": 295.0,
                "duration_seconds": 17100,
                "geometry": [
                    [33.7490, -84.3880],
                    [34.2600, -85.1600],
                    [35.1200, -85.0800],
                    [35.9400, -85.7500],
                    [36.1627, -86.7816],
                ],
                "weather_profile": {"wind_base": 21.0, "wind_peak": 34.0, "rain_peak": 0.36, "snow_peak": 0.0},
            },
        ],
    },
}


def list_sample_scenarios() -> list[dict[str, Any]]:
    """Return metadata for all sample demonstration scenarios."""
    return [
        {
            "id": s["id"],
            "title": s["title"],
            "category": s["category"],
            "description": s["description"],
            "origin": s["origin"],
            "destination": s["destination"],
            "default_load_lbs": s["default_load_lbs"],
            "default_interval_miles": s["default_interval_miles"],
            "route_count": len(s["routes"]),
        }
        for s in SCENARIO_DEFINITIONS.values()
    ]


def _synthesize_slot_weather(
    profile: dict[str, Any],
    fraction: float,
    hour_offset: int,
    horizon_hours: int | None,
) -> dict[str, Any]:
    """Deterministic corridor weather curve varying cleanly by route position and forecast hour."""
    if horizon_hours is not None and hour_offset > horizon_hours:
        return {
            "data_available": False,
            "unavailable_reason": f"Sample horizon limit (+{horizon_hours}h) reached; no invented forecast.",
            "wind_mph": None,
            "rain_in_hr": None,
            "snow_in_hr": None,
            "temp_f": None,
        }

    center = float(profile.get("localized_center", 0.52))
    width = float(profile.get("localized_width", 0.24))
    # Storm shifts slightly eastward/along corridor with hour_offset
    shifted_center = max(0.15, min(0.85, center + (hour_offset % 12 - 4) * 0.015))
    dist = abs(fraction - shifted_center)
    intensity = max(0.0, 1.0 - (dist / width) ** 1.6) if dist < width else 0.0

    # Mild temporal modulation over 48h
    time_factor = 0.85 + 0.15 * (1.0 - abs((hour_offset % 24) - 6) / 18.0)

    wind_base = float(profile["wind_base"])
    wind_peak = float(profile["wind_peak"])
    wind = round(wind_base + (wind_peak - wind_base) * intensity * time_factor, 1)
    rain = round(float(profile["rain_peak"]) * intensity * time_factor, 2)
    snow = round(float(profile["snow_peak"]) * intensity * time_factor, 2)
    temp = round(28.0 if snow > 0 else 58.0, 1)

    return {
        "data_available": True,
        "unavailable_reason": None,
        "wind_mph": wind,
        "rain_in_hr": rain,
        "snow_in_hr": snow,
        "temp_f": temp,
    }


def run_sample_scenario(
    scenario_id: str,
    departure_utc: datetime,
    load_weight_lbs: float,
    interval_miles: int,
) -> dict[str, Any]:
    """Execute the real checkpoint, risk, and recommendation engine on a sample fixture."""
    scenario = SCENARIO_DEFINITIONS.get(scenario_id)
    if not scenario:
        raise ValueError(f"Unknown sample scenario '{scenario_id}'.")

    horizon_hours = scenario.get("forecast_horizon_hours")
    analyzed_routes: list[dict[str, Any]] = []

    for route_def in scenario["routes"]:
        distance_miles = float(route_def["distance_miles"])
        duration_seconds = float(route_def["duration_seconds"])
        checkpoints = generate_checkpoints(
            geometry=route_def["geometry"],
            total_distance_miles=distance_miles,
            duration_seconds=duration_seconds,
            departure_utc=departure_utc,
            interval_miles=interval_miles,
        )

        enriched_checkpoints: list[dict[str, Any]] = []
        profile = route_def["weather_profile"]
        for cp in checkpoints:
            fraction = cp["distance_from_origin_miles"] / distance_miles if distance_miles > 0 else 0.0
            eta_hours = int(round(cp["hours_from_departure"]))
            eta_weather = _synthesize_slot_weather(profile, fraction, eta_hours, horizon_hours)
            eta_dt = datetime.fromisoformat(cp["eta_utc"])

            weather_payload = {
                **eta_weather,
                "forecast_time_utc": eta_dt.replace(minute=0, second=0, microsecond=0).isoformat()
                if eta_weather["data_available"]
                else None,
            }
            assessment = assess_weather_risk(
                eta_weather["wind_mph"] if eta_weather["data_available"] else None,
                eta_weather["rain_in_hr"] if eta_weather["data_available"] else None,
                eta_weather["snow_in_hr"] if eta_weather["data_available"] else None,
                load_weight_lbs,
            )

            heatmap_48h: list[dict[str, Any]] = []
            for h in range(0, 49):
                slot_dt = (departure_utc + timedelta(hours=h)).replace(minute=0, second=0, microsecond=0)
                slot_w = _synthesize_slot_weather(profile, fraction, h, horizon_hours)
                if slot_w["data_available"]:
                    slot_risk = assess_weather_risk(
                        slot_w["wind_mph"], slot_w["rain_in_hr"], slot_w["snow_in_hr"], load_weight_lbs
                    )
                    heatmap_48h.append(
                        {
                            "h": h,
                            "t": slot_dt.isoformat(),
                            "a": True,
                            "w": slot_w["wind_mph"],
                            "r": slot_w["rain_in_hr"],
                            "s": slot_w["snow_in_hr"],
                            "k": slot_risk.overall_risk,
                        }
                    )
                else:
                    heatmap_48h.append(
                        {
                            "h": h,
                            "t": slot_dt.isoformat(),
                            "a": False,
                            "w": None,
                            "r": None,
                            "s": None,
                            "k": "UNAVAILABLE",
                        }
                    )

            enriched_checkpoints.append(
                {
                    **cp,
                    "weather": weather_payload,
                    "risk": assessment.to_dict(),
                    "heatmap_48h": heatmap_48h,
                }
            )

        arrival_utc = departure_utc + timedelta(seconds=duration_seconds)
        route_obj = {
            "route_id": route_def["route_id"],
            "route_index": route_def["route_index"],
            "name": route_def["name"],
            "summary": route_def["summary"],
            "distance_miles": round(distance_miles, 2),
            "duration_seconds": round(duration_seconds, 1),
            "estimated_arrival_utc": arrival_utc.isoformat(),
            "geometry": route_def["geometry"],
            "provider": "sample_fixture",
            "checkpoints": enriched_checkpoints,
        }
        route_obj["metrics"] = summarize_route_risk(route_obj)
        analyzed_routes.append(route_obj)

    recommendation = recommend_routes(analyzed_routes)
    warnings = [
        f"SAMPLE DEMONSTRATION MODE ({scenario['title']}): Using deterministic test fixtures, not live external APIs."
    ]
    if horizon_hours is not None:
        warnings.append(
            f"Sample forecast horizon limited to +{horizon_hours}h to demonstrate unavailable future data handling."
        )

    return {
        "mode": "sample",
        "is_sample_data": True,
        "scenario_id": scenario["id"],
        "scenario_title": scenario["title"],
        "origin": {
            "query": scenario["origin"],
            "display_name": scenario["origin"],
            "lat": scenario["origin_coords"][0],
            "lon": scenario["origin_coords"][1],
            "source": "sample_fixture",
        },
        "destination": {
            "query": scenario["destination"],
            "display_name": scenario["destination"],
            "lat": scenario["destination_coords"][0],
            "lon": scenario["destination_coords"][1],
            "source": "sample_fixture",
        },
        "departure_utc": departure_utc.isoformat(),
        "load_weight_lbs": load_weight_lbs,
        "interval_miles": interval_miles,
        "routing_provider": "sample_fixture",
        "weather_provider": "sample_fixture",
        "routes_requested": 3,
        "routes_returned": len(recommendation["routes"]),
        "warnings": warnings,
        **recommendation,
    }
