"""
Integration test for the Krishna District downscaling demonstration.

This exercises the full path: load synthetic observations -> load
synthetic Panchayat coordinates -> downscale_weather() for each
Panchayat, using the real data files under data/prototype/.

This is separate from tests/test_downscaling.py (unit tests for the
core engine, which are left untouched) and does not modify the IDW
algorithm, Haversine implementation, or schemas.
"""

import unittest

from scripts.run_krishna_downscaling import load_observations, load_panchayats
from backend.downscaling.downscaler import downscale_weather

EXPECTED_PANCHAYATS = {
    "Challapalli",
    "Avanigadda",
    "Bapulapadu",
    "Bantumilli",
    "Gannavaram",
}


class TestKrishnaObservationsDataset(unittest.TestCase):
    def setUp(self):
        self.observations = load_observations()

    def test_at_least_five_stations(self):
        self.assertGreaterEqual(len(self.observations), 5)

    def test_every_observation_has_required_fields(self):
        required = {
            "station_id", "latitude", "longitude",
            "temperature", "rainfall", "humidity", "wind_speed",
        }
        for obs in self.observations:
            missing = required - obs.keys()
            self.assertEqual(
                missing, set(),
                f"Observation {obs.get('station_id')} missing fields: {missing}",
            )

    def test_every_observation_marked_prototype(self):
        for obs in self.observations:
            self.assertEqual(obs["source"], "prototype")

    def test_stations_are_geographically_spread(self):
        lats = {obs["latitude"] for obs in self.observations}
        lons = {obs["longitude"] for obs in self.observations}
        # Should not all be stacked on the same point.
        self.assertGreater(len(lats), 1)
        self.assertGreater(len(lons), 1)


class TestKrishnaPanchayatsDataset(unittest.TestCase):
    def setUp(self):
        self.panchayats = load_panchayats()

    def test_expected_panchayats_present(self):
        names = {p["name"] for p in self.panchayats}
        self.assertTrue(EXPECTED_PANCHAYATS.issubset(names))

    def test_panchayats_have_coordinates(self):
        for p in self.panchayats:
            self.assertIn("latitude", p)
            self.assertIn("longitude", p)
            self.assertTrue(-90.0 <= p["latitude"] <= 90.0)
            self.assertTrue(-180.0 <= p["longitude"] <= 180.0)

    def test_coordinates_not_claimed_as_official(self):
        # These coordinates come from data/prototype (no LGD retriever
        # wired up yet) -- make sure they're honestly labelled.
        for p in self.panchayats:
            self.assertEqual(p.get("coordinate_source"), "synthetic_test_coordinates")


class TestKrishnaDownscalingIntegration(unittest.TestCase):
    def setUp(self):
        self.observations = load_observations()
        self.panchayats = load_panchayats()

    def test_downscale_weather_runs_for_every_panchayat(self):
        for panchayat in self.panchayats:
            result = downscale_weather(panchayat, self.observations)
            self.assertEqual(result.panchayat, panchayat["name"])
            self.assertEqual(result.method, "IDW")
            self.assertEqual(result.source, "prototype")

    def test_all_four_variables_estimated(self):
        # Every Krishna synthetic station provides all four variables,
        # so every Panchayat result should have all four populated.
        for panchayat in self.panchayats:
            result = downscale_weather(panchayat, self.observations)
            for variable in ("temperature", "rainfall", "humidity", "wind_speed"):
                self.assertIsNotNone(getattr(result, variable))

    def test_estimates_within_plausible_bounds(self):
        temps = [obs["temperature"] for obs in self.observations]
        rains = [obs["rainfall"] for obs in self.observations]
        for panchayat in self.panchayats:
            result = downscale_weather(panchayat, self.observations)
            # IDW is a weighted average, so estimates must fall within
            # the convex range of the input observations.
            self.assertGreaterEqual(result.temperature, min(temps))
            self.assertLessEqual(result.temperature, max(temps))
            self.assertGreaterEqual(result.rainfall, min(rains))
            self.assertLessEqual(result.rainfall, max(rains))

    def test_named_panchayats_all_resolve(self):
        by_name = {p["name"]: p for p in self.panchayats}
        for name in EXPECTED_PANCHAYATS:
            self.assertIn(name, by_name)
            result = downscale_weather(by_name[name], self.observations)
            self.assertEqual(result.panchayat, name)


if __name__ == "__main__":
    unittest.main()
