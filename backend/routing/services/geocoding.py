
"""Nominatim geocoding service with caching, rate limiting, and coordinate fallback."""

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

_COORD_PATTERN = re.compile(
    r"^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$"
)

_RATE_LIMIT_LOCK = threading.Lock()
_LAST_REQUEST_TS = 0.0
_MIN_INTERVAL_SECONDS = 1.05


def _respect_nominatim_rate_limit() -> None:
    """Enforce at least one request per second for Nominatim."""
    global _LAST_REQUEST_TS

    with _RATE_LIMIT_LOCK:
        now = time.monotonic()
        elapsed = now - _LAST_REQUEST_TS

        if elapsed < _MIN_INTERVAL_SECONDS:
            time.sleep(_MIN_INTERVAL_SECONDS - elapsed)

        _LAST_REQUEST_TS = time.monotonic()


def geocode_location(query: str) -> dict[str, Any]:
    """Resolve a location name or coordinate string into coordinates."""
    cleaned = " ".join((query or "").strip().split())

    if not cleaned:
        raise GeocodingError("Location query cannot be empty.")

    # Handle coordinates directly without an external API.
    coord_match = _COORD_PATTERN.match(cleaned)

    if coord_match:
        lat = float(coord_match.group(1))
        lon = float(coord_match.group(2))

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

    # Check cache first.
    digest = hashlib.sha256(
        cleaned.lower().encode("utf-8")
    ).hexdigest()[:24]

    cache_key = f"geocode_nominatim_{digest}"
    cached = cache.get(cache_key)

    if cached is not None:
        return {**cached, "cached": True}

    _respect_nominatim_rate_limit()

    headers = {
        "User-Agent": settings.NOMINATIM_USER_AGENT,
        "Accept": "application/json",
    }

    params = {
        "q": cleaned,
        "format": "jsonv2",
        "limit": 1,
        "addressdetails": 1,
    }

    try:
        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params=params,
            headers=headers,
            timeout=settings.EXTERNAL_API_TIMEOUT,
        )

        response.raise_for_status()

        try:
            results = response.json()

        except (ValueError, json.JSONDecodeError) as exc:
            content_type = response.headers.get(
                "Content-Type", "unknown"
            )

            preview = response.text[:300]

            raise GeocodingError(
                f"Geocoding provider returned an invalid response "
                f"for '{cleaned}'.",
                details=(
                    f"HTTP {response.status_code}; "
                    f"Content-Type: {content_type}; "
                    f"Response preview: {preview!r}"
                ),
            ) from exc

        if not isinstance(results, list):
            raise GeocodingError(
                f"Geocoding provider returned an unexpected "
                f"response for '{cleaned}'.",
                details=f"Received type: {type(results).__name__}",
            )

    except requests.Timeout as exc:
        raise GeocodingError(
            f"Geocoding timed out while looking up '{cleaned}'.",
            details=str(exc),
        ) from exc

    except requests.RequestException as exc:
        raise GeocodingError(
            f"Geocoding service unavailable while looking up '{cleaned}'.",
            details=str(exc),
        ) from exc

    if not results:
        raise GeocodingError(
            f"Could not find location '{cleaned}'. "
            "Try adding a state or country."
        )

    top = results[0]

    try:
        resolved = {
            "query": cleaned,
            "display_name": top.get("display_name", cleaned),
            "lat": float(top["lat"]),
            "lon": float(top["lon"]),
            "source": "nominatim",
            "cached": False,
        }

    except (KeyError, TypeError, ValueError) as exc:
        raise GeocodingError(
            f"Geocoding provider returned incomplete "
            f"coordinates for '{cleaned}'."
        ) from exc

    # Cache successful results only.
    cache.set(
        cache_key,
        resolved,
        timeout=settings.GEOCODE_CACHE_TTL,
    )

    return resolved
