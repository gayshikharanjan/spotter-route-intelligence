"""Open-Meteo hourly forecast service with batching, unit normalization, and caching."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Sequence

import requests
from django.conf import settings
from django.core.cache import cache

from routing.exceptions import WeatherProviderError
from .risk_engine import assess_weather_risk

CM_TO_INCHES = 1.0 / 2.54
MM_TO_INCHES = 1.0 / 25.4
KMH_TO_MPH = 0.621371192237334
BATCH_SIZE = 40


def _grid_key(lat: float, lon: float) -> str:
    """Round coordinates to ~0.7 mile grid to maximize forecast cache reuse."""
    return f"{lat:.2f},{lon:.2f}"


def _parse_open_meteo_times(time_strings: Sequence[str]) -> list[datetime]:
    parsed: list[datetime] = []
    for ts in time_strings:
        dt = datetime.fromisoformat(ts)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        parsed.append(dt)
    return parsed


def _convert_series_units(
    values: Sequence[float | None],
    unit: str,
    target: str,
) -> list[float | None]:
    factor = 1.0
    normalized = (unit or "").strip().lower()
    if target == "mph" and normalized in ("km/h", "kmh"):
        factor = KMH_TO_MPH
    elif target == "inch":
        if normalized == "cm":
            factor = CM_TO_INCHES
        elif normalized == "mm":
            factor = MM_TO_INCHES
    return [round(float(v) * factor, 3) if v is not None else None for v in values]


def _normalize_single_forecast(raw: dict[str, Any]) -> dict[str, Any]:
    hourly = raw.get("hourly", {})
    units = raw.get("hourly_units", {})
    times = _parse_open_meteo_times(hourly.get("time", []))

    wind_raw = hourly.get("wind_speed_10m", [])
    rain_raw = hourly.get("rain", [])
    snow_raw = hourly.get("snowfall", [])
    temp_raw = hourly.get("temperature_2m", [])

    wind_mph = _convert_series_units(wind_raw, units.get("wind_speed_10m", "mp/h"), "mph")
    rain_in = _convert_series_units(rain_raw, units.get("rain", "inch"), "inch")
    snow_in = _convert_series_units(snow_raw, units.get("snowfall", "cm"), "inch")

    slots: dict[datetime, dict[str, Any]] = {}
    for idx, dt in enumerate(times):
        slots[dt] = {
            "wind_mph": wind_mph[idx] if idx < len(wind_mph) else None,
            "rain_in_hr": rain_in[idx] if idx < len(rain_in) else None,
            "snow_in_hr": snow_in[idx] if idx < len(snow_in) else None,
            "temp_f": round(float(temp_raw[idx]), 1) if idx < len(temp_raw) and temp_raw[idx] is not None else None,
        }

    return {
        "min_time": times[0] if times else None,
        "max_time": times[-1] if times else None,
        "slots": slots,
        "raw_units": units,
    }


def fetch_forecasts_for_coordinates(coords: Sequence[tuple[float, float]]) -> dict[str, dict[str, Any]]:
    """Fetch hourly forecasts from Open-Meteo for unique grid coordinates using batching & cache."""
    unique_points: dict[str, tuple[float, float]] = {}
    for lat, lon in coords:
        key = _grid_key(lat, lon)
        if key not in unique_points:
            unique_points[key] = (round(lat, 2), round(lon, 2))

    forecasts: dict[str, dict[str, Any]] = {}
    uncached_keys: list[str] = []

    for key in unique_points:
        safe_key = key.replace(",", "_")
        cached = cache.get(f"openmeteo_v1_{safe_key}")
        if cached is not None:
            forecasts[key] = cached
        else:
            uncached_keys.append(key)

    for start in range(0, len(uncached_keys), BATCH_SIZE):
        batch_keys = uncached_keys[start : start + BATCH_SIZE]
        lats = ",".join(str(unique_points[k][0]) for k in batch_keys)
        lons = ",".join(str(unique_points[k][1]) for k in batch_keys)

        params = {
            "latitude": lats,
            "longitude": lons,
            "hourly": "wind_speed_10m,rain,snowfall,temperature_2m",
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
            "temperature_unit": "fahrenheit",
            "timezone": "UTC",
            "forecast_days": 16,
        }

        try:
            response = requests.get(
                settings.OPEN_METEO_BASE_URL,
                params=params,
                timeout=settings.EXTERNAL_API_TIMEOUT,
            )
            if response.status_code == 429:
                raise WeatherProviderError(
                    "Open-Meteo daily/rate request limit reached (HTTP 429). "
                    "Use Sample Demonstration Mode or retry once quota resets."
                )
            response.raise_for_status()
            payload = response.json()
        except WeatherProviderError:
            raise
        except requests.Timeout as exc:
            raise WeatherProviderError("Open-Meteo weather request timed out.") from exc
        except requests.RequestException as exc:
            raise WeatherProviderError("Open-Meteo weather service is unavailable.", details=str(exc)) from exc

        items = payload if isinstance(payload, list) else [payload]
        if len(items) != len(batch_keys):
            raise WeatherProviderError(
                "Unexpected response cardinality from Open-Meteo batch forecast."
            )

        for key, item in zip(batch_keys, items):
            normalized = _normalize_single_forecast(item)
            forecasts[key] = normalized
            safe_key = key.replace(",", "_")
            cache.set(f"openmeteo_v1_{safe_key}", normalized, timeout=settings.WEATHER_CACHE_TTL)

    return forecasts


def lookup_forecast_at_time(
    forecast: dict[str, Any] | None,
    target_utc: datetime,
) -> dict[str, Any]:
    """Match target UTC time to the nearest Open-Meteo hourly slot without fabricating out-of-horizon data."""
    if not forecast or not forecast.get("slots"):
        return {
            "data_available": False,
            "unavailable_reason": "No forecast data returned by weather provider.",
            "forecast_time_utc": None,
            "wind_mph": None,
            "rain_in_hr": None,
            "snow_in_hr": None,
            "temp_f": None,
        }

    target = target_utc.astimezone(timezone.utc) if target_utc.tzinfo else target_utc.replace(tzinfo=timezone.utc)
    min_t: datetime = forecast["min_time"]
    max_t: datetime = forecast["max_time"]

    # Allow snapping within 30 minutes of the first/last hourly boundary, never beyond horizon
    if target < min_t - timedelta(minutes=30):
        return {
            "data_available": False,
            "unavailable_reason": "Arrival time precedes available Open-Meteo forecast window.",
            "forecast_time_utc": None,
            "wind_mph": None,
            "rain_in_hr": None,
            "snow_in_hr": None,
            "temp_f": None,
        }
    if target > max_t + timedelta(minutes=30):
        return {
            "data_available": False,
            "unavailable_reason": (
                f"Arrival time exceeds Open-Meteo forecast horizon (last slot: {max_t.strftime('%Y-%m-%d %H:%M UTC')})."
            ),
            "forecast_time_utc": None,
            "wind_mph": None,
            "rain_in_hr": None,
            "snow_in_hr": None,
            "temp_f": None,
        }

    # Snap to nearest hour
    floored = target.replace(minute=0, second=0, microsecond=0)
    if target.minute >= 30:
        candidate = floored + timedelta(hours=1)
    else:
        candidate = floored

    slot = forecast["slots"].get(candidate)
    if slot is None:
        # Fallback to floored or closest hour within 60 mins
        for delta_h in (0, -1, 1):
            alt = floored + timedelta(hours=delta_h)
            if alt in forecast["slots"]:
                candidate = alt
                slot = forecast["slots"][alt]
                break

    if slot is None:
        return {
            "data_available": False,
            "unavailable_reason": "Hourly forecast slot missing from provider response.",
            "forecast_time_utc": None,
            "wind_mph": None,
            "rain_in_hr": None,
            "snow_in_hr": None,
            "temp_f": None,
        }

    return {
        "data_available": True,
        "unavailable_reason": None,
        "forecast_time_utc": candidate.isoformat(),
        "wind_mph": slot["wind_mph"],
        "rain_in_hr": slot["rain_in_hr"],
        "snow_in_hr": slot["snow_in_hr"],
        "temp_f": slot["temp_f"],
    }


def build_hourly_heatmap_series(
    forecast: dict[str, Any] | None,
    base_utc: datetime,
    load_weight_lbs: float,
    max_hours: int = 48,
) -> list[dict[str, Any]]:
    """Build compact 0..48h hourly weather & risk projection for the corridor heatmap slider."""
    base = base_utc.astimezone(timezone.utc) if base_utc.tzinfo else base_utc.replace(tzinfo=timezone.utc)
    series: list[dict[str, Any]] = []

    for offset in range(0, max_hours + 1):
        slot_time = base + timedelta(hours=offset)
        weather = lookup_forecast_at_time(forecast, slot_time)
        if weather["data_available"]:
            assessment = assess_weather_risk(
                weather["wind_mph"],
                weather["rain_in_hr"],
                weather["snow_in_hr"],
                load_weight_lbs,
            )
            series.append(
                {
                    "h": offset,
                    "t": weather["forecast_time_utc"],
                    "a": True,
                    "w": weather["wind_mph"],
                    "r": weather["rain_in_hr"],
                    "s": weather["snow_in_hr"],
                    "k": assessment.overall_risk,
                }
            )
        else:
            series.append(
                {
                    "h": offset,
                    "t": slot_time.isoformat(),
                    "a": False,
                    "w": None,
                    "r": None,
                    "s": None,
                    "k": "UNAVAILABLE",
                }
            )

    return series


def enrich_checkpoints_with_weather(
    checkpoints: list[dict[str, Any]],
    forecasts: dict[str, dict[str, Any]],
    departure_utc: datetime,
    load_weight_lbs: float,
    include_heatmap: bool = True,
) -> list[dict[str, Any]]:
    """Attach forecast weather, risk assessment, and optional 48h heatmap series to checkpoints."""
    enriched: list[dict[str, Any]] = []
    for cp in checkpoints:
        key = _grid_key(cp["lat"], cp["lon"])
        forecast = forecasts.get(key)
        eta_dt = datetime.fromisoformat(cp["eta_utc"])
        weather = lookup_forecast_at_time(forecast, eta_dt)
        assessment = assess_weather_risk(
            weather["wind_mph"] if weather["data_available"] else None,
            weather["rain_in_hr"] if weather["data_available"] else None,
            weather["snow_in_hr"] if weather["data_available"] else None,
            load_weight_lbs,
        )

        cp_out = {
            **cp,
            "weather": weather,
            "risk": assessment.to_dict(),
        }
        if include_heatmap:
            cp_out["heatmap_48h"] = build_hourly_heatmap_series(
                forecast,
                departure_utc,
                load_weight_lbs,
                max_hours=48,
            )
        enriched.append(cp_out)
    return enriched
