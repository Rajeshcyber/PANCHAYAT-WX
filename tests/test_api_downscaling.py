"""
Tests for POST /api/downscale.

These use FastAPI's TestClient against a minimal app that mounts
only the downscaling router (backend/api/downscaling.py), so they
don't depend on the rest of the real application (LGD/IMD retrievers,
other routers, etc.) being present.

If FastAPI isn't installed in the environment running the tests,
these are skipped rather than failing the whole suite -- the core
engine tests (tests/test_downscaling.py) don't need FastAPI at all.
"""

import unittest

try:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    _HAS_FASTAPI = True
except ImportError:
    _HAS_FASTAPI = False


SAMPLE_REQUEST = {
    "panchayat": {
        "name": "Challapalli",
        "latitude": 16.15,
        "longitude": 80.95,
    },
    "observations": [
        {
            "latitude": 16.10,
            "longitude": 80.90,
            "temperature": 32,
            "rainfall": 10,
            "humidity": 70,
            "wind_speed": 15,
        },
        {
            "latitude": 16.20,
            "longitude": 81.00,
            "temperature": 34,
            "rainfall": 20,
            "humidity": 75,
            "wind_speed": 18,
        },
        {
            "latitude": 16.30,
            "longitude": 81.10,
            "temperature": 36,
            "rainfall": 30,
            "humidity": 80,
            "wind_speed": 21,
        },
    ],
}

REQUIRED_RESPONSE_FIELDS = {
    "panchayat", "latitude", "longitude",
    "temperature", "rainfall", "humidity", "wind_speed",
    "method", "source",
}


@unittest.skipUnless(_HAS_FASTAPI, "fastapi is not installed in this environment")
class TestDownscaleEndpoint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from backend.api.downscaling import router

        app = FastAPI()
        app.include_router(router)
        cls.client = TestClient(app)

    def test_endpoint_registered(self):
        openapi = self.client.get("/openapi.json").json()
        self.assertIn("/api/downscale", openapi["paths"])
        self.assertIn("post", openapi["paths"]["/api/downscale"])

    def test_returns_200_and_expected_fields(self):
        response = self.client.post("/api/downscale", json=SAMPLE_REQUEST)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(REQUIRED_RESPONSE_FIELDS, set(body.keys()))

    def test_response_values(self):
        response = self.client.post("/api/downscale", json=SAMPLE_REQUEST)
        body = response.json()
        self.assertEqual(body["panchayat"], "Challapalli")
        self.assertAlmostEqual(body["latitude"], 16.15)
        self.assertAlmostEqual(body["longitude"], 80.95)
        self.assertGreaterEqual(body["temperature"], 32)
        self.assertLessEqual(body["temperature"], 36)
        self.assertEqual(body["method"], "IDW")
        self.assertEqual(body["source"], "prototype")

    def test_no_usable_observations_returns_422(self):
        bad_request = {
            "panchayat": SAMPLE_REQUEST["panchayat"],
            "observations": [
                {"latitude": 16.10, "longitude": 80.90},  # no weather fields
            ],
        }
        response = self.client.post("/api/downscale", json=bad_request)
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
