"""Unit tests for deterministic lexicographic route recommendation and NO_TRAVEL handling."""

from django.test import SimpleTestCase

from routing.services.recommendation import recommend_routes


def _make_route(
    route_id: str,
    name: str,
    duration_seconds: float,
    segments: list[tuple[float, str, int]],
) -> dict:
    checkpoints = []
    cum = 0.0
    for idx, (seg_miles, risk_level, score) in enumerate(segments, start=1):
        checkpoints.append(
            {
                "checkpoint_number": idx,
                "segment_miles": seg_miles,
                "distance_from_origin_miles": cum,
                "weather": {"wind_mph": 10.0, "rain_in_hr": 0.0, "snow_in_hr": 0.0, "data_available": True},
                "risk": {
                    "overall_risk": risk_level,
                    "risk_score": score,
                    "load_rule_applied": None,
                },
            }
        )
        cum += seg_miles
    return {
        "route_id": route_id,
        "name": name,
        "distance_miles": cum,
        "duration_seconds": duration_seconds,
        "checkpoints": checkpoints,
    }


class RecommendationEngineTests(SimpleTestCase):
    def test_lexicographic_priority_severe_then_high_then_avg_then_time(self):
        # Route 1: 25 severe miles, fastest
        r1 = _make_route("r1", "Route A", 10000, [(25, "SEVERE", 4), (75, "LOW", 1)])
        # Route 2: 0 severe miles, 30 high miles
        r2 = _make_route("r2", "Route B", 12000, [(30, "HIGH", 3), (70, "LOW", 1)])
        # Route 3: 0 severe miles, 10 high miles -> should WIN
        r3 = _make_route("r3", "Route C", 14000, [(10, "HIGH", 3), (90, "LOW", 1)])

        result = recommend_routes([r1, r2, r3])
        self.assertTrue(result["suitable_route_found"])
        self.assertEqual(result["recommended_route_id"], "r3")
        self.assertEqual([r["route_id"] for r in result["routes"]], ["r3", "r2", "r1"])

    def test_tiebreak_on_average_risk_and_travel_time(self):
        # Equal severe (0) and equal high (20); r2 has lower avg risk (fewer moderate miles)
        r1 = _make_route("r1", "Route A", 10000, [(20, "HIGH", 3), (80, "MODERATE", 2)])
        r2 = _make_route("r2", "Route B", 12000, [(20, "HIGH", 3), (80, "LOW", 1)])
        # Same risk profile as r2, but faster travel time -> r3 wins!
        r3 = _make_route("r3", "Route C", 11000, [(20, "HIGH", 3), (80, "LOW", 1)])

        result = recommend_routes([r1, r2, r3])
        self.assertEqual(result["recommended_route_id"], "r3")
        self.assertEqual([r["route_id"] for r in result["routes"]], ["r3", "r2", "r1"])

    def test_no_travel_route_never_recommended_when_safe_exists(self):
        # Route A has NO_TRAVEL on 10 miles even though total avg risk would be low
        r1 = _make_route("r1", "Route A", 9000, [(10, "NO_TRAVEL", 5), (90, "LOW", 1)])
        r2 = _make_route("r2", "Route B", 15000, [(50, "SEVERE", 4), (50, "HIGH", 3)])

        result = recommend_routes([r1, r2])
        self.assertTrue(result["suitable_route_found"])
        self.assertEqual(result["recommended_route_id"], "r2")

    def test_all_routes_no_travel_returns_unsuitable(self):
        r1 = _make_route("r1", "Route A", 9000, [(25, "NO_TRAVEL", 5), (75, "LOW", 1)])
        r2 = _make_route("r2", "Route B", 10000, [(50, "NO_TRAVEL", 5), (50, "MODERATE", 2)])

        result = recommend_routes([r1, r2])
        self.assertFalse(result["suitable_route_found"])
        self.assertIsNone(result["recommended_route_id"])
        self.assertEqual(result["recommendation_status"], "ALL_NO_TRAVEL")
        self.assertIn("No route is suitable", result["recommendation_reason"])
