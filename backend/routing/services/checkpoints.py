"""Checkpoint generation along route geometries at fixed mile intervals."""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Sequence

EARTH_RADIUS_MILES = 3958.7613
MIN_ENDPOINT_GAP_MILES = 0.05


def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance in statute miles between two WGS84 coordinates."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return EARTH_RADIUS_MILES * c


def compute_polyline_cumulative_distances(geometry: Sequence[Sequence[float]]) -> list[float]:
    """Compute cumulative Haversine distances (miles) along a list of [lat, lon] points."""
    if not geometry:
        return []
    distances = [0.0]
    for idx in range(1, len(geometry)):
        seg = haversine_miles(
            float(geometry[idx - 1][0]),
            float(geometry[idx - 1][1]),
            float(geometry[idx][0]),
            float(geometry[idx][1]),
        )
        distances.append(distances[-1] + seg)
    return distances


def _interpolate_point_at_distance(
    geometry: Sequence[Sequence[float]],
    cumulative_geom_miles: Sequence[float],
    target_miles: float,
) -> tuple[float, float]:
    """Linearly interpolate [lat, lon] along polyline vertices at target_miles."""
    if target_miles <= 0.0 or len(geometry) == 1:
        return float(geometry[0][0]), float(geometry[0][1])

    total_geom = cumulative_geom_miles[-1]
    if target_miles >= total_geom:
        return float(geometry[-1][0]), float(geometry[-1][1])

    # Binary search / linear walk for the segment containing target_miles
    for idx in range(1, len(cumulative_geom_miles)):
        d_prev = cumulative_geom_miles[idx - 1]
        d_curr = cumulative_geom_miles[idx]
        if d_curr >= target_miles:
            seg_len = d_curr - d_prev
            if seg_len <= 1e-9:
                return float(geometry[idx][0]), float(geometry[idx][1])
            ratio = (target_miles - d_prev) / seg_len
            lat = float(geometry[idx - 1][0]) + ratio * (float(geometry[idx][0]) - float(geometry[idx - 1][0]))
            lon = float(geometry[idx - 1][1]) + ratio * (float(geometry[idx][1]) - float(geometry[idx - 1][1]))
            return lat, lon

    return float(geometry[-1][0]), float(geometry[-1][1])


def assign_segment_miles(distances: Sequence[float], total_distance_miles: float) -> list[float]:
    """Assign route segment length (miles) to each checkpoint using midpoint boundaries.

    Every interior checkpoint represents the interval centered around it, while the origin
    and destination checkpoints represent their half-intervals at the route ends.
    The sum of all segment_miles equals total_distance_miles exactly.
    """
    n = len(distances)
    if n == 0:
        return []
    if n == 1:
        return [round(float(total_distance_miles), 4)]

    segments: list[float] = []
    for i in range(n):
        if i == 0:
            left = 0.0
            right = (distances[0] + distances[1]) / 2.0
        elif i == n - 1:
            left = (distances[n - 2] + distances[n - 1]) / 2.0
            right = total_distance_miles
        else:
            left = (distances[i - 1] + distances[i]) / 2.0
            right = (distances[i] + distances[i + 1]) / 2.0
        segments.append(round(max(0.0, right - left), 4))
    return segments


def generate_checkpoints(
    geometry: Sequence[Sequence[float]],
    total_distance_miles: float,
    duration_seconds: float,
    departure_utc: datetime,
    interval_miles: int,
) -> list[dict]:
    """Generate ordered checkpoints along a route at the chosen mile interval.

    Always includes origin (0 mi) and destination (total_distance_miles).
    Uses provider distance/duration to compute exact proportional ETAs.
    """
    if not geometry or len(geometry) < 2:
        raise ValueError("Route geometry must contain at least two [lat, lon] coordinates.")
    if interval_miles not in (10, 25, 50):
        raise ValueError("Checkpoint interval must be 10, 25, or 50 miles.")

    geom_distances = compute_polyline_cumulative_distances(geometry)
    raw_geom_miles = geom_distances[-1]

    effective_total_miles = float(total_distance_miles) if total_distance_miles > 0 else raw_geom_miles
    if effective_total_miles <= 0:
        lat, lon = float(geometry[0][0]), float(geometry[0][1])
        return [
            {
                "checkpoint_number": 1,
                "lat": round(lat, 6),
                "lon": round(lon, 6),
                "distance_from_origin_miles": 0.0,
                "segment_miles": 0.0,
                "eta_utc": departure_utc.isoformat(),
                "hours_from_departure": 0.0,
                "is_origin": True,
                "is_destination": True,
            }
        ]

    # Build target cumulative distances along effective_total_miles
    target_distances = [0.0]
    step = float(interval_miles)
    next_mark = step
    while next_mark < effective_total_miles - MIN_ENDPOINT_GAP_MILES:
        target_distances.append(round(next_mark, 4))
        next_mark += step
    target_distances.append(round(effective_total_miles, 4))

    segment_lengths = assign_segment_miles(target_distances, effective_total_miles)

    scale = (raw_geom_miles / effective_total_miles) if effective_total_miles > 0 else 1.0
    checkpoints: list[dict] = []

    for idx, dist_miles in enumerate(target_distances):
        geom_dist = dist_miles * scale
        lat, lon = _interpolate_point_at_distance(geometry, geom_distances, geom_dist)

        fraction = dist_miles / effective_total_miles if effective_total_miles > 0 else 0.0
        eta_seconds = float(duration_seconds) * fraction
        eta_dt = departure_utc + timedelta(seconds=eta_seconds)

        checkpoints.append(
            {
                "checkpoint_number": idx + 1,
                "lat": round(lat, 6),
                "lon": round(lon, 6),
                "distance_from_origin_miles": round(dist_miles, 2),
                "segment_miles": segment_lengths[idx],
                "eta_utc": eta_dt.isoformat(),
                "hours_from_departure": round(eta_seconds / 3600.0, 2),
                "is_origin": idx == 0,
                "is_destination": idx == len(target_distances) - 1,
            }
        )

    return checkpoints
