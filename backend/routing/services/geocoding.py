
"""OpenRouteService geocoding service with caching and coordinate fallback."""

from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from typing import Any

import requests
from django.conf import settings
from django.core.cache import cache

from routing.exceptions import GeocodingError

ORS_GEOCODE_URL = "https://api.openrouteservice.org/geocode/search"

_COORD_PATTERN = re.compile(
    r"^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$"
)

_RATE_LIMIT_LOCK = threading.Lock()
_LAST_REQUEST_TS = 0.0
_MIN_INTERVAL_SECONDS = 1.05


def _respect_rate_limit() -> None:
    """Apply a small interval between external geocoding requests."""
    global _LAST_REQUEST_TS

    with _RATE_LIMIT_LOCK:
        now = time.monotonic()
        elapsed = now - _LAST_REQUEST_TS

        if elapsed < _MIN_INTERVAL_SECONDS:
            time.sleep(_MIN_INTERVAL_SECONDS - elapsed)

        _LAST_REQUEST_TS = time.monotonic()


def _get_coordinates_from_input(cleaned: str) -> dict[str, Any] | None:
    """Return coordinates directly when the input is a coordinate pair."""
    match = _COORD_PATTERN.match(cleaned)

    if not match:
        return None

    lat = float(match.group(1))
    lon = float(match.group(2))

    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise GeocodingError(
            f"Coordinates out of valid range: {cleaned}"
        )

    return {
        "query": cleaned,
        "display_name": f"{lat:.4f}, {lon:.4f}",
        "lat": lat,
        "lon": lon,
        "source": "coordinates",
        "cached": False,
    }


def geocode_location(query: str) -> dict[str, Any]:
    """Resolve a location name or coordinate string into coordinates."""
    cleaned = " ".join((query or "").strip().split())

    if not cleaned:
        raise GeocodingError("Location query cannot be empty.")

    # Coordinate input does not require an external API.
    coordinate_result = _get_coordinates_from_input(cleaned)

    if coordinate_result is not None:
        return coordinate_result

    # ORS API key is read from the backend environment.
    api_key = getattr(settings, "ORS_API_KEY", "").strip()

    if not api_key:
        raise GeocodingError(
            "OpenRouteService API key is not configured.",
            details="Set ORS_API_KEY in the backend environment variables.",
        )

    # Check cache.
    digest = hashlib.sha256(
        cleaned.lower().encode("utf-8")
    ).hexdigest()[:24]

    cache_key = f"geocode_ors_{digest}"
    cached = cache.get(cache_key)

    if cached is not None:
        return {**cached, "cached": True}

    _respect_rate_limit()

    headers = {
        "Authorization": api_key,
        "Accept": "application/json",
    }

    params = {
        "text": cleaned,
        "size": 1,
    }

    try:
        response = requests.get(
            ORS_GEOCODE_URL,
            params=params,
            headers=headers,
            timeout=settings.EXTERNAL_API_TIMEOUT,
        )

        response.raise_for_status()

        try:
            data = response.json()

        except (ValueError, json.JSONDecodeError) as exc:
            raise GeocodingError(
                f"OpenRouteService returned an invalid response "
                f"for '{cleaned}'.",
                details=(
                    f"HTTP {response.status_code}; "
                    f"Content-Type: "
                    f"{response.headers.get('Content-Type', 'unknown')}; "
                    f"Response preview: {response.text[:300]!r}"
                ),
            ) from exc

    except requests.Timeout as exc:
        raise GeocodingError(
            f"Geocoding timed out while looking up '{cleaned}'.",
            details=str(exc),
        ) from exc

    except requests.HTTPError as exc:
        response = exc.response

        status_code = (
            response.status_code if response is not None else "unknown"
        )

        response_preview = (
            response.text[:300] if response is not None else ""
        )

        raise GeocodingError(
            f"OpenRouteService rejected the geocoding request "
            f"for '{cleaned}'.",
            details=(
                f"HTTP {status_code}; "
                f"Response: {response_preview!r}"
            ),
        ) from exc

    except requests.RequestException as exc:
        raise GeocodingError(
            f"Geocoding service unavailable while looking up '{cleaned}'.",
            details=str(exc),
        ) from exc

    if not isinstance(data, dict):
        raise GeocodingError(
            "OpenRouteService returned an unexpected response.",
            details=f"Received type: {type(data).__name__}",
        )

    features = data.get("features", [])

    if not isinstance(features, list):
        raise GeocodingError(
            "OpenRouteService returned an unexpected geocoding result."
        )

    if not features:
        raise GeocodingError(
            f"Could not find location '{cleaned}'. "
            "Try adding a state or country."
        )

    feature = features[0]

    try:
        coordinates = feature["geometry"]["coordinates"]

        # GeoJSON coordinates are [longitude, latitude].
        lon = float(coordinates[0])
        lat = float(coordinates[1])

        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Coordinates out of valid range.")

        properties = feature.get("properties", {})

        resolved = {
            "query": cleaned,
            "display_name": (
                properties.get("label")
                or properties.get("name")
                or cleaned
            ),
            "lat": lat,
            "lon": lon,
            "source": "openrouteservice",
            "cached": False,
        }

    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise GeocodingError(
            f"OpenRouteService returned incomplete coordinates "
            f"for '{cleaned}'.",
            details=str(exc),
        ) from exc

    # Cache successful results only.
    cache.set(
        cache_key,
        resolved,
        timeout=settings.GEOCODE_CACHE_TTL,
    )

    return resolved
