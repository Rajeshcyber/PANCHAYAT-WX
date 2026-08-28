"""
IMDClient -- thin HTTP wrapper around the official India Meteorological
Department (IMD) public API platform.

Official documentation used to build this client (verified 2026-08-28):
    API reference: https://api.imd.gov.in/public/api_reference.html
    API portal:    https://api.imd.gov.in/public/index.php

KNOWN BLOCKER -- READ BEFORE CHANGING AUTH LOGIC
-------------------------------------------------
Every endpoint below returned **HTTP 401 Unauthorized** when called with no
credentials during development of this module. Account registration at
https://api.imd.gov.in/public/register.php is restricted to official
government email domains (gov.in, nic.in, cdot.in, cdac.in, nhai.org,
icar.org.in) -- there is no public self-service signup for a regular
developer.

The API reference page documents endpoint URLs, query parameters and
response *shapes*, but it does NOT document the exact header name/scheme
used to send credentials once you do have them. Rather than guess and
hardcode something that might be wrong, this client makes the header name
and scheme configurable via `.env`:

    IMD_API_KEY=              # the credential issued after registration
    IMD_AUTH_HEADER=Authorization
    IMD_AUTH_SCHEME=Bearer    # header value becomes "Bearer <key>"; set
                              # empty to send the raw key with no scheme.

If you have access to real IMD credentials and the correct scheme, set
these three variables and everything else in this file should work as-is
against the real API. Until then, `IMDClient` will raise `IMDConfigError`
immediately (never invents data), and `weather_retriever.py` falls back to
returning a clearly-labeled configuration-error response.

Endpoint notes
--------------
Several IMD endpoints accept an optional numeric `id` (station/district
object id) but ALSO return the full national dataset as a JSON array when
called with no `id` at all (confirmed in the official reference's sample
responses for e.g. state_district_rainfall_forecast). IMD does not publish
a district-name -> id lookup endpoint, so this client fetches the full
list and the retriever filters client-side by district/state name. This
avoids inventing an id-mapping endpoint that does not exist.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Optional

import requests


DEFAULT_BASE_URL = "https://api.imd.gov.in/api/v1"
DEFAULT_TIMEOUT_SECONDS = 10


class IMDClientError(Exception):
    """Base class for all IMDClient errors."""


class IMDConfigError(IMDClientError):
    """Raised when required configuration (base URL / credentials) is missing."""


class IMDTimeoutError(IMDClientError):
    """Raised when a request to IMD times out."""


class IMDConnectionError(IMDClientError):
    """Raised when a connection to IMD cannot be established."""


class IMDHTTPError(IMDClientError):
    """Raised for non-2xx HTTP responses from IMD (e.g. 401, 404, 500)."""

    def __init__(self, message: str, status_code: int):
        super().__init__(message)
        self.status_code = status_code


class IMDResponseError(IMDClientError):
    """Raised when IMD returns 2xx but the body is not valid/expected JSON."""


@dataclass
class IMDConfig:
    base_url: str
    api_key: Optional[str]
    auth_header: str
    auth_scheme: str
    timeout_seconds: int

    @classmethod
    def from_env(cls) -> "IMDConfig":
        return cls(
            base_url=os.getenv("IMD_BASE_URL", DEFAULT_BASE_URL).rstrip("/"),
            api_key=os.getenv("IMD_API_KEY") or None,
            auth_header=os.getenv("IMD_AUTH_HEADER", "Authorization"),
            auth_scheme=os.getenv("IMD_AUTH_SCHEME", "Bearer"),
            timeout_seconds=int(os.getenv("IMD_TIMEOUT_SECONDS", str(DEFAULT_TIMEOUT_SECONDS))),
        )


class IMDClient:
    """
    Low-level HTTP client for the official IMD API.

    Responsibility boundary (per project architecture rules): this class
    ONLY does HTTP + auth + error handling and returns raw parsed JSON.
    It does not know about our internal response schema -- that
    normalization happens in `weather_retriever.py`.
    """

    def __init__(self, config: Optional[IMDConfig] = None, session: Optional[requests.Session] = None):
        self.config = config or IMDConfig.from_env()
        self.session = session or requests.Session()

    # -- internal helpers ------------------------------------------------

    def _require_credentials(self) -> None:
        if not self.config.api_key:
            raise IMDConfigError(
                "IMD_API_KEY is not configured. Real IMD data cannot be "
                "retrieved without it. Register at "
                "https://api.imd.gov.in/public/register.php (restricted to "
                "gov.in/nic.in/cdot.in/cdac.in/nhai.org/icar.org.in email "
                "domains) and set IMD_API_KEY (and, if needed, "
                "IMD_AUTH_HEADER / IMD_AUTH_SCHEME) in your .env file."
            )

    def _headers(self) -> dict:
        self._require_credentials()
        value = f"{self.config.auth_scheme} {self.config.api_key}".strip() if self.config.auth_scheme else self.config.api_key
        return {self.config.auth_header: value, "Accept": "application/json"}

    def _get(self, path: str, params: Optional[dict] = None) -> Any:
        url = f"{self.config.base_url}/{path.lstrip('/')}"
        headers = self._headers()

        try:
            response = self.session.get(
                url, headers=headers, params=params, timeout=self.config.timeout_seconds
            )
        except requests.exceptions.Timeout as exc:
            raise IMDTimeoutError(f"Timed out calling IMD endpoint '{path}'") from exc
        except requests.exceptions.ConnectionError as exc:
            raise IMDConnectionError(f"Could not connect to IMD endpoint '{path}'") from exc
        except requests.exceptions.RequestException as exc:
            raise IMDClientError(f"Unexpected error calling IMD endpoint '{path}': {exc}") from exc

        if response.status_code == 401 or response.status_code == 403:
            raise IMDHTTPError(
                f"IMD rejected credentials for '{path}' (HTTP {response.status_code}). "
                "The configured IMD_API_KEY / IMD_AUTH_HEADER / IMD_AUTH_SCHEME are "
                "either invalid or use the wrong scheme -- IMD does not publicly "
                "document the exact auth scheme, so this may need adjusting once "
                "you have confirmed credentials with IMD.",
                status_code=response.status_code,
            )
        if not response.ok:
            raise IMDHTTPError(
                f"IMD endpoint '{path}' returned HTTP {response.status_code}: {response.text[:300]}",
                status_code=response.status_code,
            )

        if not response.content:
            raise IMDResponseError(f"IMD endpoint '{path}' returned an empty response body")

        try:
            return response.json()
        except ValueError as exc:
            raise IMDResponseError(
                f"IMD endpoint '{path}' returned a non-JSON or malformed response"
            ) from exc

    # -- public endpoint methods ------------------------------------------
    # Each mirrors one documented endpoint from api_reference.html.

    def get_state_district_rainfall_forecast(self) -> Any:
        """API 17: State District Rainfall Forecast (5 Days). Full national array."""
        return self._get("state_district_rainfall_forecast")

    def get_district_rainfall(self) -> Any:
        """API 5: District-wise Rainfall. Full national array when called with no id."""
        return self._get("districtrainfall")

    def get_district_warning(self) -> Any:
        """API 6: District-wise Warnings. Full national array when called with no id."""
        return self._get("districtwarning")

    def get_district_nowcast(self) -> Any:
        """API 4: District-wise Nowcast. Full national array when called with no id."""
        return self._get("districtnowcast")

    def get_city_forecast_mapping(self) -> Any:
        """Station-id <-> city/district mapping used by the city forecast APIs."""
        return self._get("cityforecast_mapping")

    def get_city_forecast(self, station_id: str) -> Any:
        """API 1: City Weather Forecast (7 Days) for a specific station id."""
        return self._get("cityforecast", params={"id": station_id})

    def get_current_weather(self, station_id: Optional[str] = None) -> Any:
        """API 3: Current Weather API. Full list if station_id is omitted."""
        params = {"id": station_id} if station_id else None
        return self._get("current_wx", params=params)
