"""
WeatherRetriever -- application-level retrieval + normalization for
district-level weather.

Responsibility boundary: this module accepts district/state input, calls
`IMDClient` for the raw data, filters/merges it, and normalizes it into our
internal response schema. It never talks HTTP directly (that's
`imd_client.py`'s job) and never renders anything (that's `main.py`'s job).
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any, Optional

from backend.cache import SimpleFileCache
from backend.weather.imd_client import (
    IMDClient,
    IMDClientError,
    IMDConfigError,
)

CACHE_TTL_SECONDS = 15 * 60  # weather forecasts don't need per-second freshness


def _is_mock_enabled() -> bool:
    return os.getenv("USE_MOCK_DATA", "false").strip().lower() in ("1", "true", "yes")


def _empty_response(state: str, district: str, source: str) -> dict:
    return {
        "source": source,
        "state": state,
        "district": district,
        "observed_at": None,
        "temperature": None,
        "humidity": None,
        "rainfall": None,
        "wind_speed": None,
        "forecast": [],
    }


def _mock_response(state: str, district: str) -> dict:
    """
    ONLY used when USE_MOCK_DATA=true (default false). Clearly labeled
    "MOCK" in the `source` field so it can never be confused with real IMD
    data downstream -- per project rule #2 (no fake data in production).
    """
    now = datetime.now(timezone.utc).isoformat()
    return {
        "source": "MOCK",
        "state": state,
        "district": district,
        "observed_at": now,
        "temperature": 31.5,
        "humidity": 62,
        "rainfall": 4.2,
        "wind_speed": 11.0,
        "forecast": [
            {"day": 1, "max_temp": 33.0, "min_temp": 25.0, "condition": "Partly cloudy (mock)"},
            {"day": 2, "max_temp": 32.5, "min_temp": 24.5, "condition": "Light rain (mock)"},
        ],
    }


def _match_district(record: dict, district: str, district_field_candidates=("District", "district")) -> bool:
    for field in district_field_candidates:
        value = record.get(field)
        if value and value.strip().casefold() == district.strip().casefold():
            return True
    return False


class WeatherDataUnavailable(Exception):
    """Raised (instead of returning fake data) when real IMD data cannot be retrieved."""

    def __init__(self, message: str, cause: Optional[Exception] = None):
        super().__init__(message)
        self.cause = cause


class WeatherRetriever:
    def __init__(self, client: Optional[IMDClient] = None, cache: Optional[SimpleFileCache] = None):
        self.client = client or IMDClient()
        self.cache = cache or SimpleFileCache(ttl_seconds=CACHE_TTL_SECONDS)

    def get_district_weather(self, state: str, district: str) -> dict:
        if _is_mock_enabled():
            return _mock_response(state, district)

        cache_key = f"weather_{state}_{district}"
        cached = self.cache.get(cache_key)
        if cached is not None:
            return cached

        try:
            result = self._fetch_real(state, district)
        except IMDConfigError as exc:
            # Credentials not configured at all -- clear config error, not fake data.
            raise WeatherDataUnavailable(str(exc), cause=exc) from exc
        except IMDClientError as exc:
            # Timeout / connection / HTTP / bad JSON from IMD.
            raise WeatherDataUnavailable(
                f"Could not retrieve real IMD weather data for {district}, {state}: {exc}",
                cause=exc,
            ) from exc

        self.cache.set(cache_key, result)
        return result

    def _fetch_real(self, state: str, district: str) -> dict:
        response = _empty_response(state, district, source="IMD")
        raw_forecast_entries = []

        # 5-day district rainfall forecast (state_district_rainfall_forecast)
        forecast_records = self.client.get_state_district_rainfall_forecast()
        if isinstance(forecast_records, list):
            matches = [r for r in forecast_records if _match_district(r, district)]
            if matches:
                record = matches[0]
                response["observed_at"] = record.get("date_obs")
                for day_num in range(1, 6):
                    raw_forecast_entries.append(
                        {
                            "day": day_num,
                            "rainfall_distribution": record.get(f"day{day_num}_distribution"),
                            "rainfall_distribution_percentage": record.get(
                                f"day{day_num}_distribution_percentage"
                            ),
                        }
                    )

        # Latest actual rainfall figures (districtrainfall)
        rainfall_records = self.client.get_district_rainfall()
        if isinstance(rainfall_records, list):
            matches = [r for r in rainfall_records if _match_district(r, district)]
            if matches:
                record = matches[0]
                try:
                    response["rainfall"] = float(record.get("Daily Actual"))
                except (TypeError, ValueError):
                    response["rainfall"] = record.get("Daily Actual")
                if not response["observed_at"]:
                    response["observed_at"] = record.get("Date")

        # District-wise warnings, appended to forecast for context
        warning_records = self.client.get_district_warning()
        warnings = []
        if isinstance(warning_records, list):
            matches = [r for r in warning_records if _match_district(r, district)]
            if matches:
                record = matches[0]
                for day_num in range(1, 6):
                    code = record.get(f"Day_{day_num}")
                    if code and code != "1":
                        warnings.append({"day": day_num, "warning_code": code})

        response["forecast"] = raw_forecast_entries
        if warnings:
            response["warnings"] = warnings

        # Best-effort current temperature/humidity via the city forecast
        # mapping (IMD does not key any of the above endpoints by
        # temperature -- only the station-based city forecast does).
        try:
            mapping = self.client.get_city_forecast_mapping()
            station_id = self._find_station_id(mapping, district)
            if station_id:
                city_forecast = self.client.get_city_forecast(station_id)
                self._merge_city_forecast(response, city_forecast)
        except IMDClientError:
            # Non-fatal: district rainfall/warning data above is still useful
            # even if station-level temperature lookup fails.
            pass

        return response

    @staticmethod
    def _find_station_id(mapping: Any, district: str) -> Optional[str]:
        if not isinstance(mapping, list):
            return None
        needle = district.strip().casefold()
        for entry in mapping:
            for field in ("District", "district", "City", "city", "Station_Name", "Station"):
                value = entry.get(field)
                if value and value.strip().casefold() == needle:
                    return entry.get("id") or entry.get("Station_Code") or entry.get("Station_Id")
        return None

    @staticmethod
    def _merge_city_forecast(response: dict, city_forecast: Any) -> None:
        record = None
        if isinstance(city_forecast, list) and city_forecast:
            record = city_forecast[0]
        elif isinstance(city_forecast, dict):
            record = city_forecast
        if not record:
            return

        def _to_float(value):
            try:
                return float(value)
            except (TypeError, ValueError):
                return None

        response["temperature"] = _to_float(record.get("Today_Max_temp"))
        response["humidity"] = _to_float(record.get("Relative_Humidity_at_0830"))
        response["wind_speed"] = response.get("wind_speed")  # not present in this endpoint
        response["raw_city_forecast"] = record
