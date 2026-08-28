"""
Data models for the Panchayat-level Weather Downscaling Engine.

These models define the contract between data providers (prototype
synthetic data today, IMD/LGD retrievers later) and the downscaling
engine, without either side depending on the other's internals.

Pydantic is used when available (as it will be in the PANCHAYAT-WX
backend, which already depends on it for the LGD/IMD retrievers). A
minimal dataclass-based fallback is provided so this module -- and
the rest of the downscaling engine -- can still be imported and
tested in environments where the pydantic package isn't installed.
The public shape of each model (field names/types, validation
behaviour) is identical either way.

Static type checkers (Pylance/pyright, mypy) only ever see ONE
declaration of each class -- the canonical Pydantic v2 model under
`if TYPE_CHECKING:` below. Code under the `else:` branch is
statically unreachable as far as a type checker is concerned (this
is the standard, documented behaviour of TYPE_CHECKING guards), so
the runtime-only fallback declarations inside it never register as
competing/duplicate declarations and never trigger
`reportRedeclaration`. At actual runtime, TYPE_CHECKING is always
False, so Python only ever executes the `else:` branch.
"""

from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    # ---- Canonical, type-checker-only declarations -----------------
    # This is the single source of truth for static analysis. There is
    # exactly one `class WeatherObservation`, one `class
    # PanchayatLocation`, and one `class DownscaledWeather` in the
    # entire module, from a type checker's point of view.
    from pydantic import BaseModel, Field

    class WeatherObservation(BaseModel):
        """A single point weather observation (e.g. a station reading)."""

        latitude: float = Field(..., ge=-90.0, le=90.0)
        longitude: float = Field(..., ge=-180.0, le=180.0)
        temperature: Optional[float] = None
        rainfall: Optional[float] = None
        humidity: Optional[float] = None
        wind_speed: Optional[float] = None

    class PanchayatLocation(BaseModel):
        """The target Panchayat to downscale weather for."""

        name: str
        latitude: float = Field(..., ge=-90.0, le=90.0)
        longitude: float = Field(..., ge=-180.0, le=180.0)

    class DownscaledWeather(BaseModel):
        """The downscaled weather result for a single Panchayat."""

        panchayat: str
        latitude: float = Field(..., ge=-90.0, le=90.0)
        longitude: float = Field(..., ge=-180.0, le=180.0)
        temperature: Optional[float] = None
        rainfall: Optional[float] = None
        humidity: Optional[float] = None
        wind_speed: Optional[float] = None
        method: str = "IDW"
        source: str = "prototype"

else:
    # ---- Runtime-only implementation --------------------------------
    # Not analyzed by static type checkers (see module docstring). This
    # is what actually runs in Python: real pydantic models when
    # pydantic is installed, otherwise an equivalent dataclass-based
    # fallback with the same fields and validation.
    try:
        from pydantic import BaseModel, Field

        _HAS_PYDANTIC = True

        def _lat_field():
            return Field(..., ge=-90.0, le=90.0)

        def _lon_field():
            return Field(..., ge=-180.0, le=180.0)

        class WeatherObservation(BaseModel):
            """A single point weather observation (e.g. a station reading)."""

            latitude: float = _lat_field()
            longitude: float = _lon_field()
            temperature: Optional[float] = None
            rainfall: Optional[float] = None
            humidity: Optional[float] = None
            wind_speed: Optional[float] = None

        class PanchayatLocation(BaseModel):
            """The target Panchayat to downscale weather for."""

            name: str
            latitude: float = _lat_field()
            longitude: float = _lon_field()

        class DownscaledWeather(BaseModel):
            """The downscaled weather result for a single Panchayat."""

            panchayat: str
            latitude: float = _lat_field()
            longitude: float = _lon_field()
            temperature: Optional[float] = None
            rainfall: Optional[float] = None
            humidity: Optional[float] = None
            wind_speed: Optional[float] = None
            method: str = "IDW"
            source: str = "prototype"

    except ImportError:  # pragma: no cover - exercised only without pydantic
        _HAS_PYDANTIC = False

        from dataclasses import dataclass, asdict

        def _check_lat(value, label):
            if value is None or not isinstance(value, (int, float)) or isinstance(value, bool):
                raise ValueError(f"{label} must be numeric")
            if not (-90.0 <= value <= 90.0):
                raise ValueError(f"{label} must be between -90 and 90")

        def _check_lon(value, label):
            if value is None or not isinstance(value, (int, float)) or isinstance(value, bool):
                raise ValueError(f"{label} must be numeric")
            if not (-180.0 <= value <= 180.0):
                raise ValueError(f"{label} must be between -180 and 180")

        @dataclass
        class WeatherObservation:
            latitude: float
            longitude: float
            temperature: Optional[float] = None
            rainfall: Optional[float] = None
            humidity: Optional[float] = None
            wind_speed: Optional[float] = None

            def __post_init__(self):
                _check_lat(self.latitude, "latitude")
                _check_lon(self.longitude, "longitude")

            def model_dump(self):
                return asdict(self)

            # Backward-compatible alias -- Pydantic v1's `.dict()`
            # (superseded by `.model_dump()` in v2) is still called by
            # some existing code.
            dict = model_dump

        @dataclass
        class PanchayatLocation:
            name: str
            latitude: float
            longitude: float

            def __post_init__(self):
                _check_lat(self.latitude, "latitude")
                _check_lon(self.longitude, "longitude")

            def model_dump(self):
                return asdict(self)

            dict = model_dump

        @dataclass
        class DownscaledWeather:
            panchayat: str
            latitude: float
            longitude: float
            temperature: Optional[float] = None
            rainfall: Optional[float] = None
            humidity: Optional[float] = None
            wind_speed: Optional[float] = None
            method: str = "IDW"
            source: str = "prototype"

            def __post_init__(self):
                _check_lat(self.latitude, "latitude")
                _check_lon(self.longitude, "longitude")

            def model_dump(self):
                return asdict(self)

            dict = model_dump
