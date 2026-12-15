"""Routing provider abstraction with OpenRouteService primary and OSRM fallback."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

import requests
from django.conf import settings
from django.core.cache import cache

from routing.exceptions import RoutingProviderError

METERS_TO_MILES = 0.000621371192237334


@dataclass
class RouteCandidate:
    """Normalized driving route returned by any routing provider."""

    route_id: str
    route_index: int
    name: str
    summary: str
    distance_miles: float
    duration_seconds: float
    geometry: list[list[float]]  # [[lat, lon], ...]
    provider: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "route_id": self.route_id,
            "route_index": self.route_index,
            "name": self.name,
            "summary": self.summary,
            "distance_miles": round(self.distance_miles, 2),
            "duration_seconds": round(self.duration_seconds, 1),
            "geometry": self.geometry,
            "provider": self.provider,
        }


@dataclass
class RoutingResult:
    """Container for routing provider response and any limitation notices."""

    routes: list[RouteCandidate]
    provider: str
    warnings: list[str] = field(default_factory=list)
    cached: bool = False


class BaseRoutingProvider(ABC):
    """Abstract base class so alternative routing engines can be swapped cleanly."""

    provider_name: str = "base"

    @abstractmethod
    def get_routes(
        self,
        origin_lat: float,
        origin_lon: float,
        dest_lat: float,
        dest_lon: float,
        max_alternatives: int = 3,
    ) -> RoutingResult:
        """Fetch up to max_alternatives real driving routes."""


def _extract_ors_summary(feature: dict[str, Any], index: int) -> str:
    props = feature.get("properties", {})
    segments = props.get("segments", [])
    road_names: list[str] = []
    for seg in segments:
        for step in seg.get("steps", []):
            name = (step.get("name") or "").strip()
            if name and name != "-" and name not in road_names:
                road_names.append(name)
            if len(road_names) >= 3:
                break
        if len(road_names) >= 3:
            break
    if road_names:
        return f"via {', '.join(road_names)}"
    return f"Truck Corridor {index + 1}"


def _extract_osrm_summary(route_obj: dict[str, Any], index: int) -> str:
    legs = route_obj.get("legs", [])
    road_names: list[str] = []
    for leg in legs:
        leg_summary = (leg.get("summary") or "").strip()
        if leg_summary:
            return f"via {leg_summary}"
        for step in leg.get("steps", []):
            ref = (step.get("ref") or step.get("name") or "").strip()
            if ref and ref not in road_names:
                road_names.append(ref)
            if len(road_names) >= 3:
                break
    if road_names:
        return f"via {', '.join(road_names)}"
    return f"Route Option {index + 1}"


class OpenRouteServiceProvider(BaseRoutingProvider):
    """OpenRouteService HGV/truck directions provider."""

    provider_name = "openrouteservice"
    endpoint = "https://api.openrouteservice.org/v2/directions/driving-hgv/geojson"

    def __init__(self, api_key: str):
        self.api_key = api_key

    def _request_ors(self, payload: dict[str, Any]) -> dict[str, Any]:
        headers = {
            "Authorization": self.api_key,
            "Content-Type": "application/json",
            "Accept": "application/json, application/geo+json",
        }
        response = requests.post(
            self.endpoint,
            json=payload,
            headers=headers,
            timeout=settings.EXTERNAL_API_TIMEOUT,
        )
        if response.status_code >= 400:
            try:
                err_body = response.json()
            except ValueError:
                err_body = response.text
            raise RoutingProviderError(
                f"OpenRouteService returned HTTP {response.status_code}.",
                details=err_body,
            )
        return response.json()

    def get_routes(
        self,
        origin_lat: float,
        origin_lon: float,
        dest_lat: float,
        dest_lon: float,
        max_alternatives: int = 3,
    ) -> RoutingResult:
        warnings: list[str] = []
        base_payload: dict[str, Any] = {
            "coordinates": [[origin_lon, origin_lat], [dest_lon, dest_lat]],
            "instructions": True,
        }

        data: dict[str, Any]
        if max_alternatives > 1:
            alt_payload = {
                **base_payload,
                "alternative_routes": {
                    "target_count": min(3, max_alternatives),
                    "weight_factor": 1.4,
                    "share_factor": 0.6,
                },
            }
            try:
                data = self._request_ors(alt_payload)
            except RoutingProviderError as exc:
                # ORS public tier rejects alternative_routes on longer trips (~>100km).
                # Retry single truck route cleanly instead of failing.
                warnings.append(
                    "OpenRouteService could not generate multi-route alternatives for this trip distance; "
                    "retrieving primary HGV route."
                )
                try:
                    data = self._request_ors(base_payload)
                except RoutingProviderError as retry_exc:
                    raise retry_exc from exc
        else:
            data = self._request_ors(base_payload)

        features = data.get("features", [])
        if not features:
            raise RoutingProviderError("OpenRouteService returned no drivable routes between these locations.")

        routes: list[RouteCandidate] = []
        for idx, feature in enumerate(features[:max_alternatives]):
            coords = feature.get("geometry", {}).get("coordinates", [])
            lat_lon_geom = [[float(pt[1]), float(pt[0])] for pt in coords if len(pt) >= 2]
            summary_obj = feature.get("properties", {}).get("summary", {})
            distance_m = float(summary_obj.get("distance", 0.0))
            duration_s = float(summary_obj.get("duration", 0.0))
            route_summary = _extract_ors_summary(feature, idx)

            routes.append(
                RouteCandidate(
                    route_id=f"route-{idx + 1}",
                    route_index=idx,
                    name=f"Route {chr(65 + idx)}",
                    summary=route_summary,
                    distance_miles=distance_m * METERS_TO_MILES,
                    duration_seconds=duration_s,
                    geometry=lat_lon_geom,
                    provider=self.provider_name,
                )
            )

        if len(routes) < max_alternatives:
            warnings.append(
                f"OpenRouteService returned {len(routes)} route(s) out of {max_alternatives} requested."
            )

        return RoutingResult(routes=routes, provider=self.provider_name, warnings=warnings)


class OSRMProvider(BaseRoutingProvider):
    """Open-source OSRM routing provider (OpenStreetMap road network)."""

    provider_name = "osrm"
    base_url = "https://router.project-osrm.org/route/v1/driving"

    def get_routes(
        self,
        origin_lat: float,
        origin_lon: float,
        dest_lat: float,
        dest_lon: float,
        max_alternatives: int = 3,
    ) -> RoutingResult:
        url = f"{self.base_url}/{origin_lon:.6f},{origin_lat:.6f};{dest_lon:.6f},{dest_lat:.6f}"
        params = {
            "overview": "full",
            "geometries": "geojson",
            "alternatives": str(min(3, max_alternatives)),
            "steps": "true",
        }
        try:
            response = requests.get(url, params=params, timeout=settings.EXTERNAL_API_TIMEOUT)
            response.raise_for_status()
            data = response.json()
        except requests.Timeout as exc:
            raise RoutingProviderError("Routing service timed out while computing routes.") from exc
        except requests.RequestException as exc:
            raise RoutingProviderError("Routing service unavailable.", details=str(exc)) from exc

        if data.get("code") != "Ok" or not data.get("routes"):
            raise RoutingProviderError(
                "No drivable route found between the specified locations.",
                details=data.get("message"),
            )

        routes: list[RouteCandidate] = []
        for idx, route_obj in enumerate(data["routes"][:max_alternatives]):
            coords = route_obj.get("geometry", {}).get("coordinates", [])
            lat_lon_geom = [[float(pt[1]), float(pt[0])] for pt in coords if len(pt) >= 2]
            distance_m = float(route_obj.get("distance", 0.0))
            duration_s = float(route_obj.get("duration", 0.0))
            route_summary = _extract_osrm_summary(route_obj, idx)

            routes.append(
                RouteCandidate(
                    route_id=f"route-{idx + 1}",
                    route_index=idx,
                    name=f"Route {chr(65 + idx)}",
                    summary=route_summary,
                    distance_miles=distance_m * METERS_TO_MILES,
                    duration_seconds=duration_s,
                    geometry=lat_lon_geom,
                    provider=self.provider_name,
                )
            )

        warnings: list[str] = []
        if len(routes) < max_alternatives:
            warnings.append(
                f"Routing provider returned {len(routes)} alternative route(s) for this corridor."
            )

        return RoutingResult(routes=routes, provider=self.provider_name, warnings=warnings)


def fetch_routes_with_fallback(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    max_alternatives: int = 3,
) -> RoutingResult:
    """Resolve routes using configured provider (ORS primary, OSRM fallback) with caching."""
    cache_key = (
        f"routes_{origin_lat:.4f}_{origin_lon:.4f}_{dest_lat:.4f}_{dest_lon:.4f}_{max_alternatives}_"
        f"{'ors' if settings.ORS_API_KEY else 'osrm'}"
    )
    cached = cache.get(cache_key)
    if cached is not None:
        return RoutingResult(
            routes=[RouteCandidate(**r) for r in cached["routes"]],
            provider=cached["provider"],
            warnings=list(cached["warnings"]),
            cached=True,
        )

    warnings: list[str] = []
    result: RoutingResult | None = None

    if settings.ORS_API_KEY:
        ors = OpenRouteServiceProvider(settings.ORS_API_KEY)
        try:
            result = ors.get_routes(origin_lat, origin_lon, dest_lat, dest_lon, max_alternatives)
            # If ORS only gave 1 route due to long-distance alternative restriction and OSRM fallback is enabled,
            # try OSRM to provide up to 3 real alternatives while disclosing the provider switch.
            if len(result.routes) < 2 and settings.ENABLE_OSRM_FALLBACK:
                try:
                    osrm_result = OSRMProvider().get_routes(
                        origin_lat, origin_lon, dest_lat, dest_lon, max_alternatives
                    )
                    if len(osrm_result.routes) > len(result.routes):
                        osrm_result.warnings.insert(
                            0,
                            "OpenRouteService returned only 1 route for this trip distance; "
                            "switched to OSRM to evaluate real alternative driving routes.",
                        )
                        result = osrm_result
                except RoutingProviderError:
                    pass
        except RoutingProviderError as exc:
            if not settings.ENABLE_OSRM_FALLBACK:
                raise
            warnings.append(f"OpenRouteService failed ({exc.message}); using OSRM open-source fallback.")

    if result is None:
        if not settings.ENABLE_OSRM_FALLBACK:
            raise RoutingProviderError(
                "ORS_API_KEY is not configured and OSRM fallback is disabled."
            )
        if not settings.ORS_API_KEY:
            warnings.append(
                "ORS_API_KEY is not configured; using OSRM open-source routing fallback (car profile)."
            )
        result = OSRMProvider().get_routes(origin_lat, origin_lon, dest_lat, dest_lon, max_alternatives)
        result.warnings = warnings + result.warnings

    cache.set(
        cache_key,
        {
            "routes": [r.to_dict() for r in result.routes],
            "provider": result.provider,
            "warnings": result.warnings,
        },
        timeout=settings.ROUTE_CACHE_TTL,
    )
    return result
