"""
Tests for WeatherRetriever. IMDClient is stubbed out entirely -- no network,
no credentials required.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from backend.cache import SimpleFileCache
from backend.weather.imd_client import IMDConfigError
from backend.weather.weather_retriever import (
    WeatherDataUnavailable,
    WeatherRetriever,
    _mock_response,
)


@pytest.fixture()
def tmp_cache():
    with tempfile.TemporaryDirectory() as tmp:
        yield SimpleFileCache(cache_dir=Path(tmp), ttl_seconds=900)


def test_mock_mode_returns_clearly_labeled_mock_data(monkeypatch, tmp_cache):
    monkeypatch.setenv("USE_MOCK_DATA", "true")
    retriever = WeatherRetriever(client=MagicMock(), cache=tmp_cache)
    result = retriever.get_district_weather("Andhra Pradesh", "Krishna")
    assert result["source"] == "MOCK"
    assert result["district"] == "Krishna"


def test_config_error_raises_weather_data_unavailable(monkeypatch, tmp_cache):
    monkeypatch.setenv("USE_MOCK_DATA", "false")
    client = MagicMock()
    client.get_state_district_rainfall_forecast.side_effect = IMDConfigError("no key")
    retriever = WeatherRetriever(client=client, cache=tmp_cache)

    with pytest.raises(WeatherDataUnavailable):
        retriever.get_district_weather("Andhra Pradesh", "Krishna")


def test_real_data_is_normalized_and_filtered_by_district(monkeypatch, tmp_cache):
    monkeypatch.setenv("USE_MOCK_DATA", "false")
    client = MagicMock()
    client.get_state_district_rainfall_forecast.return_value = [
        {
            "date_obs": "2026-08-28",
            "Obj_id": "1",
            "District": "Krishna",
            "State": "ANDHRA PRADESH",
            "day1_distribution": "Widespread",
            "day1_distribution_percentage": "Stations [76-100]%",
        },
        {
            "date_obs": "2026-08-28",
            "Obj_id": "2",
            "District": "Guntur",
            "State": "ANDHRA PRADESH",
        },
    ]
    client.get_district_rainfall.return_value = [
        {"District": "KRISHNA", "Date": "2026-08-28", "Daily Actual": "3.50"},
    ]
    client.get_district_warning.return_value = [
        {"District": "Krishna", "Day_1": "2", "Day_2": "1"},
    ]
    client.get_city_forecast_mapping.return_value = [
        {"District": "Krishna", "id": "42295"},
    ]
    client.get_city_forecast.return_value = [
        {
            "Today_Max_temp": "34.2",
            "Relative_Humidity_at_0830": "70",
        }
    ]

    retriever = WeatherRetriever(client=client, cache=tmp_cache)
    result = retriever.get_district_weather("Andhra Pradesh", "Krishna")

    assert result["source"] == "IMD"
    assert result["district"] == "Krishna"
    assert result["rainfall"] == 3.5
    assert result["temperature"] == 34.2
    assert result["humidity"] == 70.0
    assert len(result["forecast"]) == 5
    assert result["warnings"] == [{"day": 1, "warning_code": "2"}]
    client.get_city_forecast.assert_called_once_with("42295")


def test_result_is_cached(monkeypatch, tmp_cache):
    monkeypatch.setenv("USE_MOCK_DATA", "false")
    client = MagicMock()
    client.get_state_district_rainfall_forecast.return_value = []
    client.get_district_rainfall.return_value = []
    client.get_district_warning.return_value = []
    client.get_city_forecast_mapping.return_value = []

    retriever = WeatherRetriever(client=client, cache=tmp_cache)
    retriever.get_district_weather("Andhra Pradesh", "Krishna")
    retriever.get_district_weather("Andhra Pradesh", "Krishna")

    # Second call should be served from cache, not call IMD again.
    assert client.get_state_district_rainfall_forecast.call_count == 1


def test_mock_response_never_uses_source_imd():
    result = _mock_response("Andhra Pradesh", "Krishna")
    assert result["source"] != "IMD"
