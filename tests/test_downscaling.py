"""
Tests for the Panchayat-level Weather Downscaling Engine.

Uses only synthetic observations -- no IMD/LGD calls, no network.
Written against the standard library's unittest so it runs whether
or not pytest is installed (pytest will also happily collect and
run unittest.TestCase classes).
"""

import math
import unittest

from backend.downscaling.distance import haversine_distance_km
from backend.downscaling.idw import idw_interpolate
from backend.downscaling.downscaler import downscale_weather

# Synthetic stations, as specified in the task.
STATION_A = {"latitude": 16.10, "longitude": 80.90, "temperature": 32, "rainfall": 10}
STATION_B = {"latitude": 16.20, "longitude": 81.00, "temperature": 34, "rainfall": 20}
STATION_C = {"latitude": 16.30, "longitude": 81.10, "temperature": 36, "rainfall": 30}

TARGET = {"name": "Challapalli", "latitude": 16.15, "longitude": 80.95}


class TestHaversineDistance(unittest.TestCase):
    def test_known_distance_is_reasonable(self):
        # Station A -> Station C is roughly a 30km diagonal hop given
        # ~0.1-0.2 degree separation in this region.
        dist = haversine_distance_km(
            STATION_A["latitude"], STATION_A["longitude"],
            STATION_C["latitude"], STATION_C["longitude"],
        )
        self.assertGreater(dist, 0)
        self.assertLess(dist, 50)  # sanity bound, not a tight assertion

    def test_zero_distance_for_same_point(self):
        dist = haversine_distance_km(16.15, 80.95, 16.15, 80.95)
        self.assertAlmostEqual(dist, 0.0, places=6)

    def test_symmetric(self):
        d1 = haversine_distance_km(16.10, 80.90, 16.30, 81.10)
        d2 = haversine_distance_km(16.30, 81.10, 16.10, 80.90)
        self.assertAlmostEqual(d1, d2, places=9)

    def test_invalid_latitude_raises(self):
        with self.assertRaises(ValueError):
            haversine_distance_km(120.0, 80.9, 16.1, 80.9)

    def test_invalid_longitude_raises(self):
        with self.assertRaises(ValueError):
            haversine_distance_km(16.1, 200.0, 16.1, 80.9)

    def test_non_numeric_raises(self):
        with self.assertRaises(ValueError):
            haversine_distance_km(None, 80.9, 16.1, 80.9)


class TestIDWInterpolate(unittest.TestCase):
    def setUp(self):
        self.observations = [STATION_A, STATION_B, STATION_C]

    def test_returns_value_within_observation_range(self):
        value = idw_interpolate(
            TARGET["latitude"], TARGET["longitude"],
            self.observations, value_key="temperature",
        )
        self.assertGreaterEqual(value, 32)
        self.assertLessEqual(value, 36)

    def test_rainfall_within_observation_range(self):
        value = idw_interpolate(
            TARGET["latitude"], TARGET["longitude"],
            self.observations, value_key="rainfall",
        )
        self.assertGreaterEqual(value, 10)
        self.assertLessEqual(value, 30)

    def test_exact_station_location_returns_station_value(self):
        value = idw_interpolate(
            STATION_B["latitude"], STATION_B["longitude"],
            self.observations, value_key="temperature",
        )
        self.assertEqual(value, STATION_B["temperature"])

    def test_closer_station_has_more_influence(self):
        # A point much closer to Station A than to B or C should be
        # pulled strongly toward Station A's temperature (32).
        near_a_lat = STATION_A["latitude"] + 0.001
        near_a_lon = STATION_A["longitude"] + 0.001
        value = idw_interpolate(
            near_a_lat, near_a_lon, self.observations, value_key="temperature",
        )
        self.assertLess(value, 32.5)

    def test_missing_coordinates_are_ignored(self):
        obs = [
            {"latitude": None, "longitude": 80.9, "temperature": 100},  # bad, ignored
            STATION_B,
            STATION_C,
        ]
        value = idw_interpolate(
            TARGET["latitude"], TARGET["longitude"], obs, value_key="temperature",
        )
        # Should be unaffected by the bad reading -- stays within B/C's range.
        self.assertGreaterEqual(value, 34)
        self.assertLessEqual(value, 36)

    def test_missing_requested_value_is_ignored(self):
        obs = [
            {"latitude": 16.11, "longitude": 80.91},  # no temperature at all
            STATION_B,
            STATION_C,
        ]
        value = idw_interpolate(
            TARGET["latitude"], TARGET["longitude"], obs, value_key="temperature",
        )
        self.assertGreaterEqual(value, 34)
        self.assertLessEqual(value, 36)

    def test_invalid_numeric_value_is_ignored(self):
        obs = [
            {"latitude": 16.11, "longitude": 80.91, "temperature": float("nan")},
            STATION_B,
            STATION_C,
        ]
        value = idw_interpolate(
            TARGET["latitude"], TARGET["longitude"], obs, value_key="temperature",
        )
        self.assertGreaterEqual(value, 34)
        self.assertLessEqual(value, 36)

    def test_no_usable_observations_raises(self):
        with self.assertRaises(ValueError):
            idw_interpolate(
                TARGET["latitude"], TARGET["longitude"], [], value_key="temperature",
            )

    def test_all_observations_missing_value_raises(self):
        obs = [
            {"latitude": 16.11, "longitude": 80.91},
            {"latitude": 16.21, "longitude": 81.01},
        ]
        with self.assertRaises(ValueError):
            idw_interpolate(
                TARGET["latitude"], TARGET["longitude"], obs, value_key="temperature",
            )


class TestDownscaleWeather(unittest.TestCase):
    def setUp(self):
        self.observations = [STATION_A, STATION_B, STATION_C]

    def test_returns_all_available_variables(self):
        result = downscale_weather(TARGET, self.observations)
        result_dict = result.dict() if hasattr(result, "dict") else result.model_dump()

        self.assertEqual(result_dict["panchayat"], "Challapalli")
        self.assertAlmostEqual(result_dict["latitude"], 16.15)
        self.assertAlmostEqual(result_dict["longitude"], 80.95)

        # temperature and rainfall are present in all synthetic stations.
        self.assertIsNotNone(result_dict["temperature"])
        self.assertIsNotNone(result_dict["rainfall"])
        self.assertGreaterEqual(result_dict["temperature"], 32)
        self.assertLessEqual(result_dict["temperature"], 36)

        # humidity / wind_speed were never provided by any station,
        # so they should be left as None rather than fabricated.
        self.assertIsNone(result_dict["humidity"])
        self.assertIsNone(result_dict["wind_speed"])

    def test_method_is_idw(self):
        result = downscale_weather(TARGET, self.observations)
        self.assertEqual(result.method, "IDW")

    def test_source_is_prototype(self):
        result = downscale_weather(TARGET, self.observations)
        self.assertEqual(result.source, "prototype")

    def test_handles_missing_observations_safely(self):
        obs = [
            {"latitude": None, "longitude": 80.9, "temperature": 999},
            STATION_B,
            STATION_C,
        ]
        result = downscale_weather(TARGET, obs)
        self.assertIsNotNone(result.temperature)
        self.assertLess(result.temperature, 999)

    def test_raises_when_no_usable_observations_at_all(self):
        obs = [
            {"latitude": None, "longitude": None},
            {"latitude": 16.1, "longitude": 80.9},  # no weather fields at all
        ]
        with self.assertRaises(ValueError):
            downscale_weather(TARGET, obs)

    def test_all_four_variables_present_when_data_available(self):
        obs = [
            {"latitude": 16.10, "longitude": 80.90, "temperature": 32, "rainfall": 10,
             "humidity": 70, "wind_speed": 12},
            {"latitude": 16.30, "longitude": 81.10, "temperature": 36, "rainfall": 30,
             "humidity": 80, "wind_speed": 18},
        ]
        result = downscale_weather(TARGET, obs)
        for variable in ("temperature", "rainfall", "humidity", "wind_speed"):
            self.assertIsNotNone(getattr(result, variable))


if __name__ == "__main__":
    unittest.main()
