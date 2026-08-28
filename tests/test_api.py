"""
Tests for the FastAPI endpoints in backend/main.py. The weather and
administration retrievers on the app instance are monkeypatched with
in-memory fakes -- no real network calls, no real credentials, no
dependency on data/cache/ contents.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend import main
from backend.administration.admin_retriever import AdministrationDataUnavailable
from backend.weather.weather_retriever import WeatherDataUnavailable


class FakeWeatherRetriever:
    def __init__(self, response=None, error=None):
        self._response = response
        self._error = error

    def get_district_weather(self, state, district):
        if self._error:
            raise self._error
        return self._response


class FakeAdminRetriever:
    def __init__(self, response=None, error=None, districts=None):
        self._response = response
        self._error = error
        self._districts = districts or []

    def get_administration(self, state, district):
        if self._error:
            raise self._error
        return self._response

    def list_districts(self, state):
        if self._error:
            raise self._error
        return self._districts


@pytest.fixture()
def client(monkeypatch):
    return TestClient(main.app)


def test_health_check(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"project": "PANCHAYAT-WX", "status": "running"}


def test_weather_endpoint_success(monkeypatch, client):
    fake_response = {"source": "IMD", "state": "Andhra Pradesh", "district": "Krishna"}
    monkeypatch.setattr(main, "weather_retriever", FakeWeatherRetriever(response=fake_response))

    response = client.get("/api/weather/Krishna")
    assert response.status_code == 200
    assert response.json() == fake_response


def test_weather_endpoint_unavailable_returns_503(monkeypatch, client):
    monkeypatch.setattr(
        main, "weather_retriever", FakeWeatherRetriever(error=WeatherDataUnavailable("IMD_API_KEY missing"))
    )

    response = client.get("/api/weather/Krishna")
    assert response.status_code == 503
    assert "IMD_API_KEY" in response.json()["detail"]


def test_administration_endpoint_success(monkeypatch, client):
    fake_response = {"state": "Andhra Pradesh", "district": "Krishna", "mandals": []}
    monkeypatch.setattr(main, "admin_retriever", FakeAdminRetriever(response=fake_response))

    response = client.get("/api/administration/Krishna")
    assert response.status_code == 200
    assert response.json() == fake_response


def test_administration_endpoint_not_found_returns_404(monkeypatch, client):
    monkeypatch.setattr(
        main,
        "admin_retriever",
        FakeAdminRetriever(error=AdministrationDataUnavailable("no dataset cached")),
    )

    response = client.get("/api/administration/Krishna")
    assert response.status_code == 404


def test_combined_district_endpoint_calls_both_independently(monkeypatch, client):
    weather_response = {"source": "IMD", "district": "Krishna"}
    admin_response = {"district": "Krishna", "mandals": []}
    monkeypatch.setattr(main, "weather_retriever", FakeWeatherRetriever(response=weather_response))
    monkeypatch.setattr(main, "admin_retriever", FakeAdminRetriever(response=admin_response))

    response = client.get("/api/district/Krishna")
    assert response.status_code == 200
    body = response.json()
    assert body["weather"] == weather_response
    assert body["administration"] == admin_response
    assert "errors" not in body


def test_combined_district_endpoint_reports_partial_failure(monkeypatch, client):
    weather_response = {"source": "IMD", "district": "Krishna"}
    monkeypatch.setattr(main, "weather_retriever", FakeWeatherRetriever(response=weather_response))
    monkeypatch.setattr(
        main,
        "admin_retriever",
        FakeAdminRetriever(error=AdministrationDataUnavailable("no dataset cached")),
    )

    response = client.get("/api/district/Krishna")
    assert response.status_code == 200  # weather still succeeded
    body = response.json()
    assert body["weather"] == weather_response
    assert body["administration"] == {}
    assert "administration" in body["errors"]


def test_districts_endpoint(monkeypatch, client):
    monkeypatch.setattr(main, "admin_retriever", FakeAdminRetriever(districts=["Krishna", "Guntur"]))

    response = client.get("/api/districts")
    assert response.status_code == 200
    assert response.json()["districts"] == ["Krishna", "Guntur"]


def test_districts_endpoint_empty_when_unavailable(monkeypatch, client):
    monkeypatch.setattr(
        main, "admin_retriever", FakeAdminRetriever(error=AdministrationDataUnavailable("none"))
    )

    response = client.get("/api/districts")
    assert response.status_code == 200
    assert response.json()["districts"] == []
