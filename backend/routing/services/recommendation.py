"""Route Recommendation Engine implementing deterministic lexicographic ranking."""

from __future__ import annotations

from typing import Any

from .risk_engine import RISK_SCORES


def summarize_route_risk(route: dict[str, Any]) -> dict[str, Any]:
    """Aggregate segment-weighted weather risk metrics across a route's checkpoints."""
    checkpoints = route.get("checkpoints", [])
    total_distance = float(route.get("distance_miles", 0.0))

    severe_miles = 0.0
    high_miles = 0.0
    moderate_miles = 0.0
    low_miles = 0.0
    no_travel_miles = 0.0
    unavailable_miles = 0.0

    weighted_score_sum = 0.0
    available_miles = 0.0

    max_wind = 0.0
    max_rain = 0.0
    max_snow = 0.0
    has_wind = False
    has_rain = False
    has_snow = False
    load_rules_triggered: set[str] = set()
    worst_score = 0

    for cp in checkpoints:
        seg_miles = float(cp.get("segment_miles", 0.0))
        risk = cp.get("risk", {})
        overall_risk = risk.get("overall_risk", "UNAVAILABLE")
        risk_score = risk.get("risk_score")
        weather = cp.get("weather", {})

        if weather.get("wind_mph") is not None:
            has_wind = True
            max_wind = max(max_wind, float(weather["wind_mph"]))
        if weather.get("rain_in_hr") is not None:
            has_rain = True
            max_rain = max(max_rain, float(weather["rain_in_hr"]))
        if weather.get("snow_in_hr") is not None:
            has_snow = True
            max_snow = max(max_snow, float(weather["snow_in_hr"]))

        if risk.get("load_rule_applied"):
            load_rules_triggered.add(risk["load_rule_applied"])

        if overall_risk == "NO_TRAVEL":
            no_travel_miles += seg_miles
        elif overall_risk == "SEVERE":
            severe_miles += seg_miles
        elif overall_risk == "HIGH":
            high_miles += seg_miles
        elif overall_risk == "MODERATE":
            moderate_miles += seg_miles
        elif overall_risk == "LOW":
            low_miles += seg_miles
        else:
            unavailable_miles += seg_miles

        if risk_score is not None:
            weighted_score_sum += float(risk_score) * seg_miles
            available_miles += seg_miles
            worst_score = max(worst_score, int(risk_score))

    average_risk = round(weighted_score_sum / available_miles, 3) if available_miles > 0 else None
    has_no_travel = no_travel_miles > 0 or any(
        cp.get("risk", {}).get("overall_risk") == "NO_TRAVEL" for cp in checkpoints
    )

    if worst_score > 0:
        worst_risk_level = next(lvl for lvl, sc in RISK_SCORES.items() if sc == worst_score)
    else:
        worst_risk_level = "UNAVAILABLE"

    return {
        "total_distance_miles": round(total_distance, 2),
        "severe_miles": round(severe_miles, 2),
        "high_miles": round(high_miles, 2),
        "moderate_miles": round(moderate_miles, 2),
        "low_miles": round(low_miles, 2),
        "no_travel_miles": round(no_travel_miles, 2),
        "unavailable_miles": round(unavailable_miles, 2),
        "available_coverage_pct": round((available_miles / total_distance) * 100.0, 1)
        if total_distance > 0
        else 100.0,
        "average_risk": average_risk,
        "has_no_travel": has_no_travel,
        "worst_risk_level": worst_risk_level,
        "max_wind_mph": round(max_wind, 1) if has_wind else None,
        "max_rain_in_hr": round(max_rain, 2) if has_rain else None,
        "max_snow_in_hr": round(max_snow, 2) if has_snow else None,
        "load_rules_triggered": sorted(load_rules_triggered),
        "checkpoint_count": len(checkpoints),
    }


def route_sort_key(route: dict[str, Any]) -> tuple:
    """Deterministic lexicographic comparison key:
    0. Eligible (non-NO_TRAVEL) before NO_TRAVEL routes
    1. Fewest SEVERE miles
    2. Fewest HIGH miles
    3. Lowest average risk
    4. Shortest travel time
    """
    metrics = route["metrics"]
    avg_risk = metrics["average_risk"]
    avg_risk_sortable = avg_risk if avg_risk is not None else 999.0
    return (
        1 if metrics["has_no_travel"] else 0,
        round(metrics["severe_miles"], 4),
        round(metrics["high_miles"], 4),
        round(avg_risk_sortable, 4),
        round(float(route.get("duration_seconds", 0.0)), 2),
        int(route.get("route_index", 0)),
    )


def _format_duration(seconds: float) -> str:
    total_mins = int(round(seconds / 60.0))
    hours, mins = divmod(total_mins, 60)
    if hours <= 0:
        return f"{mins}m"
    return f"{hours}h {mins:02d}m"


def _build_explanation(winner: dict[str, Any], ranked: list[dict[str, Any]]) -> str:
    m = winner["metrics"]
    duration_str = winner.get("duration_display") or _format_duration(winner.get("duration_seconds", 0))
    avg_str = f"{m['average_risk']:.2f}" if m["average_risk"] is not None else "N/A"

    base_desc = (
        f"{winner['name']} is recommended with {m['severe_miles']:.1f} SEVERE miles, "
        f"{m['high_miles']:.1f} HIGH miles, an average risk score of {avg_str}, "
        f"and an estimated travel time of {duration_str}."
    )

    if len(ranked) == 1:
        return base_desc + " Only 1 route was returned by the routing provider."

    comparisons: list[str] = []
    for other in ranked[1:]:
        om = other["metrics"]
        if om["has_no_travel"]:
            comparisons.append(
                f"{other['name']} was disqualified due to {om['no_travel_miles']:.1f} NO TRAVEL miles"
            )
        elif om["severe_miles"] > m["severe_miles"]:
            comparisons.append(
                f"{other['name']} had more SEVERE exposure ({om['severe_miles']:.1f} vs {m['severe_miles']:.1f} mi)"
            )
        elif om["high_miles"] > m["high_miles"]:
            comparisons.append(
                f"{other['name']} had more HIGH-risk exposure ({om['high_miles']:.1f} vs {m['high_miles']:.1f} mi)"
            )
        elif (om["average_risk"] or 999) > (m["average_risk"] or 999):
            comparisons.append(
                f"{other['name']} carried a higher average risk ({om['average_risk']:.2f} vs {avg_str})"
            )
        else:
            other_dur = other.get("duration_display") or _format_duration(other.get("duration_seconds", 0))
            comparisons.append(f"{other['name']} required a longer travel time ({other_dur} vs {duration_str})")

    return f"{base_desc} Outranked alternatives: {'; '.join(comparisons)}."


def recommend_routes(routes: list[dict[str, Any]]) -> dict[str, Any]:
    """Evaluate, rank, and select the safest route from analyzed candidates."""
    if not routes:
        return {
            "suitable_route_found": False,
            "recommended_route_id": None,
            "recommendation_status": "NO_ROUTES",
            "recommendation_reason": "No driving routes were available for evaluation.",
            "routes": [],
        }

    enriched: list[dict[str, Any]] = []
    for idx, route in enumerate(routes):
        route_copy = dict(route)
        route_copy.setdefault("route_index", idx)
        route_copy.setdefault("duration_display", _format_duration(float(route_copy.get("duration_seconds", 0.0))))
        if "metrics" not in route_copy:
            route_copy["metrics"] = summarize_route_risk(route_copy)
        enriched.append(route_copy)

    ranked = sorted(enriched, key=route_sort_key)

    if all(r["metrics"]["average_risk"] is None for r in ranked):
        for pos, r in enumerate(ranked, start=1):
            r["rank"] = pos
            r["is_recommended"] = False
            r["recommendation_label"] = "WEATHER UNAVAILABLE"
        return {
            "suitable_route_found": False,
            "recommended_route_id": None,
            "recommendation_status": "WEATHER_UNAVAILABLE",
            "recommendation_reason": (
                "Driving routes were generated, but live weather forecast data is currently unavailable "
                "for all checkpoints. Weather safety cannot be certified without forecast telemetry."
            ),
            "routes": ranked,
        }

    eligible = [r for r in ranked if not r["metrics"]["has_no_travel"]]

    if not eligible:
        for pos, r in enumerate(ranked, start=1):
            r["rank"] = pos
            r["is_recommended"] = False
            r["recommendation_label"] = "NO TRAVEL - UNSAFE"

        reasons = [
            f"{r['name']} ({r['metrics']['no_travel_miles']:.1f} mi NO TRAVEL)"
            for r in ranked
        ]
        return {
            "suitable_route_found": False,
            "recommended_route_id": None,
            "recommendation_status": "ALL_NO_TRAVEL",
            "recommendation_reason": (
                "No route is suitable under the supplied safety rules. "
                f"NO TRAVEL conditions affect all evaluated routes: {', '.join(reasons)}."
            ),
            "routes": ranked,
        }

    winner = ranked[0]
    for pos, r in enumerate(ranked, start=1):
        r["rank"] = pos
        is_winner = r["route_id"] == winner["route_id"]
        r["is_recommended"] = is_winner
        if r["metrics"]["has_no_travel"]:
            r["recommendation_label"] = "NO TRAVEL - DO NOT DISPATCH"
        elif is_winner:
            r["recommendation_label"] = "RECOMMENDED"
        else:
            r["recommendation_label"] = f"ALTERNATIVE #{pos}"

    return {
        "suitable_route_found": True,
        "recommended_route_id": winner["route_id"],
        "recommendation_status": "RECOMMENDED",
        "recommendation_reason": _build_explanation(winner, ranked),
        "routes": ranked,
    }
