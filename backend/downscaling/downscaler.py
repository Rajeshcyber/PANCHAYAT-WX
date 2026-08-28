"""
Panchayat-level Weather Downscaling Engine.

Converts a set of coarse-resolution weather observations (station or
district level, from any provider) into an estimated weather value
for a single Panchayat, using Inverse Distance Weighting (IDW).

This module is intentionally independent of any specific data
provider. It accepts plain observations (dicts or WeatherObservation
instances) and a target location (dict or PanchayatLocation
instance), so the same engine works with today's synthetic
prototype data and, later, with real IMD/LGD-sourced data -- without
any changes to the interpolation logic itself.
"""

from typing import Any, Dict, Sequence, Union,List

from backend.downscaling.idw import idw_interpolate
from backend.downscaling.schemas import (
    DownscaledWeather,
    PanchayatLocation,
    WeatherObservation,
)

# The weather variables this engine knows how to downscale.
WEATHER_VARIABLES = ("temperature", "rainfall", "humidity", "wind_speed")

_METHOD = "IDW"
_SOURCE = "prototype"


def _to_dict(obj: Any) -> Dict[str, Any]:
    """Normalize a pydantic model / dataclass / plain dict into a dict."""
    if isinstance(obj, dict):
        return obj
    if hasattr(obj, "model_dump"):  # pydantic v2
        return obj.model_dump()
    if hasattr(obj, "dict"):  # pydantic v1, or our dataclass fallback
        return obj.dict()
    raise TypeError(f"Unsupported type for downscaling input: {type(obj).__name__}")


def downscale_weather(
    panchayat: Union[PanchayatLocation, Dict[str, Any]],
    observations: Sequence[Union[WeatherObservation, Dict[str, Any]]],
) -> DownscaledWeather:
    """
    Estimate weather at a Panchayat's location from nearby observations.

    Each of temperature, rainfall, humidity, and wind_speed is
    interpolated independently via IDW, using only the observations
    that carry a usable value for that particular variable. A
    variable is omitted (left as None) if none of the observations
    have usable data for it.

    Args:
        panchayat: The target Panchayat (name, latitude, longitude).
        observations: A list of weather observations (any station,
            district, or synthetic source) with latitude, longitude,
            and one or more weather variables.

    Returns:
        A DownscaledWeather result with method="IDW" and
        source="prototype". This is a prototype estimate, not
        real IMD data.

    Raises:
        ValueError: If no observations have any usable data at all.
    """
    panchayat_dict = _to_dict(panchayat)
    obs_dicts = [_to_dict(obs) for obs in observations] if observations else []

    target_lat = panchayat_dict["latitude"]
    target_lon = panchayat_dict["longitude"]

    results: Dict[str, Any] = {}
    any_variable_succeeded = False

    for variable in WEATHER_VARIABLES:
        try:
            results[variable] = idw_interpolate(
                target_lat=target_lat,
                target_lon=target_lon,
                observations=obs_dicts,
                value_key=variable,
            )
            any_variable_succeeded = True
        except ValueError:
            # No usable observations for this particular variable --
            # leave it out of the result rather than failing the
            # whole request.
            results[variable] = None

    if not any_variable_succeeded:
        raise ValueError(
            "No usable observations available to downscale any weather variable"
        )

    return DownscaledWeather(
        panchayat=panchayat_dict["name"],
        latitude=target_lat,
        longitude=target_lon,
        temperature=results["temperature"],
        rainfall=results["rainfall"],
        humidity=results["humidity"],
        wind_speed=results["wind_speed"],
        method=_METHOD,
        source=_SOURCE,
    )
