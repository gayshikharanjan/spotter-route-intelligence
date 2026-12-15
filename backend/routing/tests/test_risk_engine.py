"""Unit tests for wind, rain, snow, and load weight thresholds in risk_engine."""

from django.test import SimpleTestCase

from routing.services.risk_engine import (
    UNAVAILABLE_RISK,
    assess_weather_risk,
    classify_rain,
    classify_snow,
    classify_wind_base,
)


class RiskEngineThresholdTests(SimpleTestCase):
    def test_wind_thresholds(self):
        self.assertEqual(classify_wind_base(0.0), "LOW")
        self.assertEqual(classify_wind_base(24.9), "LOW")
        self.assertEqual(classify_wind_base(25.0), "MODERATE")
        self.assertEqual(classify_wind_base(34.9), "MODERATE")
        self.assertEqual(classify_wind_base(35.0), "HIGH")
        self.assertEqual(classify_wind_base(44.9), "HIGH")
        self.assertEqual(classify_wind_base(45.0), "SEVERE")
        self.assertEqual(classify_wind_base(54.9), "SEVERE")
        self.assertEqual(classify_wind_base(55.0), "NO_TRAVEL")
        self.assertEqual(classify_wind_base(72.0), "NO_TRAVEL")

    def test_rain_thresholds(self):
        self.assertEqual(classify_rain(0.0), "LOW")
        self.assertEqual(classify_rain(0.09), "LOW")
        self.assertEqual(classify_rain(0.10), "MODERATE")
        self.assertEqual(classify_rain(0.25), "MODERATE")
        self.assertEqual(classify_rain(0.26), "HIGH")
        self.assertEqual(classify_rain(0.50), "HIGH")
        self.assertEqual(classify_rain(0.51), "SEVERE")
        self.assertEqual(classify_rain(1.00), "SEVERE")
        self.assertEqual(classify_rain(1.01), "NO_TRAVEL")

    def test_snow_thresholds(self):
        self.assertEqual(classify_snow(0.0), "LOW")
        self.assertEqual(classify_snow(0.49), "LOW")
        self.assertEqual(classify_snow(0.50), "MODERATE")
        self.assertEqual(classify_snow(1.00), "MODERATE")
        self.assertEqual(classify_snow(1.01), "HIGH")
        self.assertEqual(classify_snow(2.00), "HIGH")
        self.assertEqual(classify_snow(2.01), "SEVERE")
        self.assertEqual(classify_snow(3.00), "SEVERE")
        self.assertEqual(classify_snow(3.01), "NO_TRAVEL")

    def test_load_rules_boundaries(self):
        # Wind >= 55 mph is NO_TRAVEL regardless of load
        light_extreme = assess_weather_risk(55.0, 0.0, 0.0, 1000.0)
        self.assertEqual(light_extreme.overall_risk, "NO_TRAVEL")

        # Wind 45-54 mph AND load > 30,000 lb -> NO_TRAVEL (30,000 stays SEVERE, 30,001 upgrades)
        at_30k = assess_weather_risk(48.0, 0.0, 0.0, 30000.0)
        self.assertEqual(at_30k.overall_risk, "SEVERE")
        self.assertIsNone(at_30k.load_rule_applied)

        over_30k = assess_weather_risk(48.0, 0.0, 0.0, 30001.0)
        self.assertEqual(over_30k.overall_risk, "NO_TRAVEL")
        self.assertIsNotNone(over_30k.load_rule_applied)

        # Wind 35-44 mph AND load > 40,000 lb -> upgrade to SEVERE (40,000 stays HIGH, 40,001 upgrades)
        at_40k = assess_weather_risk(38.0, 0.0, 0.0, 40000.0)
        self.assertEqual(at_40k.overall_risk, "HIGH")
        self.assertIsNone(at_40k.load_rule_applied)

        over_40k = assess_weather_risk(38.0, 0.0, 0.0, 40001.0)
        self.assertEqual(over_40k.overall_risk, "SEVERE")
        self.assertIsNotNone(over_40k.load_rule_applied)

    def test_highest_risk_dominates_without_averaging_down(self):
        # Low wind + low rain + severe snow must yield SEVERE, not MODERATE/HIGH
        result = assess_weather_risk(5.0, 0.0, 2.5, 45000.0)
        self.assertEqual(result.overall_risk, "SEVERE")
        self.assertEqual(result.wind_risk, "LOW")
        self.assertEqual(result.rain_risk, "LOW")
        self.assertEqual(result.snow_risk, "SEVERE")
        self.assertEqual(result.dominant_factors, ["snow"])

    def test_unavailable_weather_never_faked_as_low(self):
        result = assess_weather_risk(None, 0.0, 0.0, 30000.0)
        self.assertEqual(result.overall_risk, UNAVAILABLE_RISK)
        self.assertIsNone(result.risk_score)
        self.assertFalse(result.data_available)
