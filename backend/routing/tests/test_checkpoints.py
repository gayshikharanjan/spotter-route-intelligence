"""Unit tests for checkpoint generation, segment miles, and ETA calculation."""

from datetime import datetime, timezone
from django.test import SimpleTestCase

from routing.services.checkpoints import generate_checkpoints


class CheckpointGenerationTests(SimpleTestCase):
    def setUp(self):
        # Roughly ~100 mile corridor
        self.geometry = [
            [40.0, -90.0],
            [40.724, -90.0],
            [41.448, -90.0],
        ]
        self.departure = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)

    def test_intervals_10_25_50_include_endpoints_and_exact_segment_sum(self):
        total_distance = 100.0
        duration_seconds = 7200.0  # 2 hours

        for interval in (10, 25, 50):
            cps = generate_checkpoints(
                geometry=self.geometry,
                total_distance_miles=total_distance,
                duration_seconds=duration_seconds,
                departure_utc=self.departure,
                interval_miles=interval,
            )
            self.assertGreaterEqual(len(cps), 2)
            self.assertEqual(cps[0]["distance_from_origin_miles"], 0.0)
            self.assertTrue(cps[0]["is_origin"])
            self.assertEqual(cps[-1]["distance_from_origin_miles"], 100.0)
            self.assertTrue(cps[-1]["is_destination"])

            segment_sum = sum(cp["segment_miles"] for cp in cps)
            self.assertAlmostEqual(segment_sum, total_distance, places=2)

    def test_eta_scales_proportionally_with_distance_and_duration(self):
        cps = generate_checkpoints(
            geometry=self.geometry,
            total_distance_miles=100.0,
            duration_seconds=7200.0,  # 2h => 50 mi = +1h, 100 mi = +2h
            departure_utc=self.departure,
            interval_miles=25,
        )
        # Expect checkpoints at 0, 25, 50, 75, 100 miles
        self.assertEqual([cp["distance_from_origin_miles"] for cp in cps], [0.0, 25.0, 50.0, 75.0, 100.0])
        self.assertEqual(cps[0]["hours_from_departure"], 0.0)
        self.assertEqual(cps[1]["hours_from_departure"], 0.5)
        self.assertEqual(cps[2]["hours_from_departure"], 1.0)
        self.assertEqual(cps[3]["hours_from_departure"], 1.5)
        self.assertEqual(cps[4]["hours_from_departure"], 2.0)

        self.assertEqual(cps[2]["eta_utc"], "2026-12-16T13:00:00+00:00")
        self.assertEqual(cps[4]["eta_utc"], "2026-12-16T14:00:00+00:00")

    def test_midpoint_segment_attribution_for_non_multiple_distance(self):
        cps = generate_checkpoints(
            geometry=self.geometry,
            total_distance_miles=60.0,
            duration_seconds=3600.0,
            departure_utc=self.departure,
            interval_miles=25,
        )
        # Checkpoints at 0, 25, 50, 60 -> segments:
        # [0, 12.5]=12.5, [12.5, 37.5]=25.0, [37.5, 55.0]=17.5, [55.0, 60.0]=5.0
        self.assertEqual([cp["distance_from_origin_miles"] for cp in cps], [0.0, 25.0, 50.0, 60.0])
        self.assertEqual([cp["segment_miles"] for cp in cps], [12.5, 25.0, 17.5, 5.0])
