"""
Tests for IMDClient. Never hits the real network or requires real
credentials -- HTTP is mocked throughout.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
import requests

from backend.weather.imd_client import (
    IMDClient,
    IMDConfig,
    IMDConfigError,
    IMDConnectionError,
    IMDHTTPError,
    IMDResponseError,
    IMDTimeoutError,
)


def make_client(api_key="test-key", session=None) -> IMDClient:
    config = IMDConfig(
        base_url="https://api.imd.gov.in/api/v1",
        api_key=api_key,
        auth_header="Authorization",
        auth_scheme="Bearer",
        timeout_seconds=5,
    )
    return IMDClient(config=config, session=session or MagicMock())


def test_missing_api_key_raises_config_error():
    client = make_client(api_key=None)
    with pytest.raises(IMDConfigError):
        client.get_district_rainfall()


def test_successful_call_returns_parsed_json():
    session = MagicMock()
    response = MagicMock()
    response.ok = True
    response.status_code = 200
    response.content = b'[{"District": "Krishna"}]'
    response.json.return_value = [{"District": "Krishna"}]
    session.get.return_value = response

    client = make_client(session=session)
    result = client.get_district_rainfall()

    assert result == [{"District": "Krishna"}]
    session.get.assert_called_once()


def test_401_raises_http_error_with_status_code():
    session = MagicMock()
    response = MagicMock()
    response.ok = False
    response.status_code = 401
    response.text = "Unauthorized"
    session.get.return_value = response

    client = make_client(session=session)
    with pytest.raises(IMDHTTPError) as exc_info:
        client.get_district_rainfall()
    assert exc_info.value.status_code == 401


def test_timeout_is_wrapped():
    session = MagicMock()
    session.get.side_effect = requests.exceptions.Timeout()

    client = make_client(session=session)
    with pytest.raises(IMDTimeoutError):
        client.get_district_rainfall()


def test_connection_error_is_wrapped():
    session = MagicMock()
    session.get.side_effect = requests.exceptions.ConnectionError()

    client = make_client(session=session)
    with pytest.raises(IMDConnectionError):
        client.get_district_rainfall()


def test_empty_body_raises_response_error():
    session = MagicMock()
    response = MagicMock()
    response.ok = True
    response.status_code = 200
    response.content = b""
    session.get.return_value = response

    client = make_client(session=session)
    with pytest.raises(IMDResponseError):
        client.get_district_rainfall()


def test_invalid_json_raises_response_error():
    session = MagicMock()
    response = MagicMock()
    response.ok = True
    response.status_code = 200
    response.content = b"not json"
    response.json.side_effect = ValueError()
    session.get.return_value = response

    client = make_client(session=session)
    with pytest.raises(IMDResponseError):
        client.get_district_rainfall()


def test_config_from_env_defaults(monkeypatch):
    monkeypatch.delenv("IMD_API_KEY", raising=False)
    monkeypatch.delenv("IMD_BASE_URL", raising=False)
    config = IMDConfig.from_env()
    assert config.base_url == "https://api.imd.gov.in/api/v1"
    assert config.api_key is None
