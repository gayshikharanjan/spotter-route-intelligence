"""API endpoint validation, weather unit normalization, sample scenario, and resilience tests."""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from django.test import TestCase
from rest_framework.test import APIClient

from routing.exceptions import GeocodingError, WeatherProviderError
from routing.services.routing_provider import RouteCandidate, RoutingResult
from routing.services.weather import _normalize_single_forecast, lookup_forecast_at_time


class ApiEndpointTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_health_endpoint(self):
        resp = self.client.get("/api/health/")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "ok")
        self.assertIn("providers", data)

    def test_samples_list_endpoint(self):
        resp = self.client.get("/api/samples/")
        self.assertEqual(resp.status_code, 200)
        scenarios = resp.json()["scenarios"]
        self.assertGreaterEqual(len(scenarios), 8)

    def test_geocode_accepts_direct_coordinates_and_rejects_blank(self):
        ok_resp = self.client.post("/api/geocode/", {"query": "41.8781, -87.6298"}, format="json")
        self.assertEqual(ok_resp.status_code, 200)
        self.assertAlmostEqual(ok_resp.json()["lat"], 41.8781)
        self.assertAlmostEqual(ok_resp.json()["lon"], -87.6298)

        bad_resp = self.client.post("/api/geocode/", {"query": "   "}, format="json")
        self.assertEqual(bad_resp.status_code, 400)

    def test_analyze_validation_rejects_invalid_inputs(self):
        resp = self.client.post(
            "/api/analyze/",
            {
                "mode": "live",
                "origin": "",
                "destination": "Chicago, IL",
                "departure_date": "2026-12-16",
                "departure_time": "08:00",
                "load_weight_lbs": 35000,
                "interval_miles": 15,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 400)
        body = resp.json()
        self.assertIn("error", body)
        self.assertEqual(body["error"]["code"], "validation_error")

    def test_recommend_endpoint_ranks_routes(self):
        payload = {
            "routes": [
                {
                    "route_id": "r1",
                    "name": "Route A",
                    "distance_miles": 100.0,
                    "duration_seconds": 7000,
                    "checkpoints": [
                        {
                            "checkpoint_number": 1,
                            "segment_miles": 100.0,
                            "weather": {"wind_mph": 40.0, "rain_in_hr": 0.0, "snow_in_hr": 0.0, "data_available": True},
                            "risk": {"overall_risk": "SEVERE", "risk_score": 4, "load_rule_applied": None},
                        }
                    ],
                },
                {
                    "route_id": "r2",
                    "name": "Route B",
                    "distance_miles": 110.0,
                    "duration_seconds": 7500,
                    "checkpoints": [
                        {
                            "checkpoint_number": 1,
                            "segment_miles": 110.0,
                            "weather": {"wind_mph": 15.0, "rain_in_hr": 0.0, "snow_in_hr": 0.0, "data_available": True},
                            "risk": {"overall_risk": "LOW", "risk_score": 1, "load_rule_applied": None},
                        }
                    ],
                },
            ]
        }
        resp = self.client.post("/api/recommend/", payload, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["recommended_route_id"], "r2")

    def test_sample_mode_all_scenarios_succeed_and_flag_sample_data(self):
        samples_resp = self.client.get("/api/samples/")
        for scenario in samples_resp.json()["scenarios"]:
            resp = self.client.post(
                "/api/analyze/",
                {
                    "mode": "sample",
                    "scenario_id": scenario["id"],
                    "departure_date": "2026-12-16",
                    "departure_time": "08:00",
                    "utc_offset_minutes": 0,
                    "load_weight_lbs": scenario["default_load_lbs"],
                    "interval_miles": scenario["default_interval_miles"],
                },
                format="json",
            )
            self.assertEqual(resp.status_code, 200, msg=f"Failed scenario {scenario['id']}")
            payload = resp.json()
            self.assertTrue(payload["is_sample_data"])
            self.assertEqual(payload["mode"], "sample")
            if scenario["id"] == "no_travel_all":
                self.assertFalse(payload["suitable_route_found"])
                self.assertIsNone(payload["recommended_route_id"])
            else:
                self.assertTrue(payload["suitable_route_found"])
                self.assertIsNotNone(payload["recommended_route_id"])

            first_cp = payload["routes"][0]["checkpoints"][0]
            self.assertEqual(len(first_cp["heatmap_48h"]), 49)

    def test_open_meteo_unit_conversion_and_horizon_boundary(self):
        raw = {
            "hourly_units": {
                "wind_speed_10m": "km/h",
                "rain": "mm",
                "snowfall": "cm",
            },
            "hourly": {
                "time": ["2026-12-16T12:00", "2026-12-16T13:00"],
                "wind_speed_10m": [50.0, 20.0],
                "rain": [25.4, 0.0],
                "snowfall": [2.54, 0.0],
                "temperature_2m": [32.0, 34.0],
            },
        }
        normalized = _normalize_single_forecast(raw)
        slot = lookup_forecast_at_time(normalized, datetime(2026, 12, 16, 12, 10, tzinfo=timezone.utc))
        self.assertTrue(slot["data_available"])
        self.assertAlmostEqual(slot["wind_mph"], 31.07, places=1)
        self.assertAlmostEqual(slot["rain_in_hr"], 1.0, places=2)
        self.assertAlmostEqual(slot["snow_in_hr"], 1.0, places=2)

        # Beyond horizon must return data_available=False, never fake weather
        beyond = lookup_forecast_at_time(
            normalized, datetime(2026, 12, 16, 13, 0, tzinfo=timezone.utc) + timedelta(hours=5)
        )
        self.assertFalse(beyond["data_available"])
        self.assertIsNone(beyond["wind_mph"])

    @patch("routing.services.analyzer.geocode_location", side_effect=GeocodingError("Nominatim unreachable"))
    def test_external_api_failure_returns_clean_json_error(self, _mock_geo):
        resp = self.client.post(
            "/api/analyze/",
            {
                "mode": "live",
                "origin": "Chicago, IL",
                "destination": "Detroit, MI",
                "departure_date": "2026-12-16",
                "departure_time": "09:00",
                "load_weight_lbs": 35000,
                "interval_miles": 25,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()["error"]["code"], "geocoding_error")

    @patch(
        "routing.services.analyzer.fetch_forecasts_for_coordinates",
        side_effect=WeatherProviderError("Open-Meteo daily limit exceeded (429)"),
    )
    @patch("routing.services.analyzer.fetch_routes_with_fallback")
    @patch("routing.services.analyzer.geocode_location")
    def test_weather_provider_failure_degrades_gracefully_without_faking_weather(
        self, mock_geo, mock_routes, _mock_weather
    ):
        mock_geo.side_effect = [
            {"query": "Chicago, IL", "display_name": "Chicago, IL", "lat": 41.88, "lon": -87.63, "source": "nominatim"},
            {"query": "Indianapolis, IN", "display_name": "Indianapolis, IN", "lat": 39.77, "lon": -86.16, "source": "nominatim"},
        ]
        mock_routes.return_value = RoutingResult(
            routes=[
                RouteCandidate(
                    route_id="route-1",
                    route_index=0,
                    name="Route A",
                    summary="via I-65 S",
                    distance_miles=180.0,
                    duration_seconds=10800.0,
                    geometry=[[41.88, -87.63], [39.77, -86.16]],
                    provider="osrm",
                )
            ],
            provider="osrm",
        )
        resp = self.client.post(
            "/api/analyze/",
            {
                "mode": "live",
                "origin": "Chicago, IL",
                "destination": "Indianapolis, IN",
                "departure_date": "2026-12-16",
                "departure_time": "09:00",
                "load_weight_lbs": 35000,
                "interval_miles": 25,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertFalse(data["suitable_route_found"])
        self.assertEqual(data["recommendation_status"], "WEATHER_UNAVAILABLE")
        self.assertFalse(data["routes"][0]["checkpoints"][0]["weather"]["data_available"])
        self.assertEqual(data["routes"][0]["checkpoints"][0]["risk"]["overall_risk"], "UNAVAILABLE")

