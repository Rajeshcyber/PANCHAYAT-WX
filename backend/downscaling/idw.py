"""
Generic Inverse Distance Weighting (IDW) interpolation.

This module is deliberately data-source agnostic: it knows nothing
about IMD, LGD, or any particular provider. It only knows how to
interpolate a numeric value at a target point from a list of
observations that carry latitude/longitude and a named value.
"""

import math
from typing import Any, Dict, List, Optional, Tuple

from backend.downscaling.distance import haversine_distance_km

# Distance (km) below which a station is treated as co-located with
# the target, to avoid division-by-zero / near-infinite weights.
_EXACT_MATCH_TOLERANCE_KM = 1e-6


def _coerce_finite_float(value: Any) -> Optional[float]:
    """
    Validate that `value` is a real, finite number and return it as a
    `float`. Returns `None` (rather than raising) if `value` is
    missing, non-numeric, a bool, NaN, or infinite -- callers use the
    `None` result to skip the observation.

    Doing the `isinstance` narrowing and the `float()` conversion in
    one place means every caller gets a plain `float | None` back, so
    type checkers can narrow it with a simple `is None` check instead
    of seeing an unresolved `Any | None` at the point of use.
    """
    if value is None or isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if math.isnan(number) or math.isinf(number):
        return None
    return number


def _validate_power(power: Any) -> float:
    """Validate that `power` is a positive, finite number."""
    numeric_power = _coerce_finite_float(power)
    if numeric_power is None or numeric_power <= 0:
        raise ValueError(f"power must be a positive finite number, got {power!r}")
    return numeric_power


def idw_interpolate(
    target_lat: float,
    target_lon: float,
    observations: List[Dict[str, Any]],
    value_key: str,
    power: float = 2.0,
) -> float:
    """
    Estimate a value at (target_lat, target_lon) from a list of
    observations using Inverse Distance Weighting.

    weight_i = 1 / distance_i ** power
    estimate = sum(weight_i * value_i) / sum(weight_i)

    If an observation is located (within floating-point tolerance)
    exactly at the target coordinates, that observation's value is
    returned directly, bypassing weighting entirely.

    Observations are skipped (ignored) if they:
      - are missing latitude/longitude,
      - have invalid/non-numeric coordinates,
      - are missing the requested value_key,
      - have a non-numeric or invalid value for value_key.

    Args:
        target_lat: Latitude of the interpolation target.
        target_lon: Longitude of the interpolation target.
        observations: List of dicts, each with at least "latitude",
            "longitude", and the field named by value_key.
        value_key: Which field to interpolate (e.g. "temperature").
        power: IDW power parameter (default 2.0).

    Returns:
        The interpolated (or exact-matched) value as a float.

    Raises:
        ValueError: If there are no usable observations for value_key.
        ValueError: If `power` is not a positive, finite number.
    """
    validated_power = _validate_power(power)

    usable: List[Tuple[float, float]] = []

    for obs in observations or []:
        if not isinstance(obs, dict):
            continue

        lat = _coerce_finite_float(obs.get("latitude"))
        lon = _coerce_finite_float(obs.get("longitude"))
        value = _coerce_finite_float(obs.get(value_key))

        # Explicit narrowing: once each of these passes, the type
        # checker knows lat/lon/value are `float`, not `Any | None`.
        if lat is None or lon is None or value is None:
            continue
        if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lon <= 180.0):
            continue

        try:
            distance = haversine_distance_km(target_lat, target_lon, lat, lon)
        except ValueError:
            continue

        usable.append((distance, value))

    if not usable:
        raise ValueError(
            f"No usable observations available to interpolate '{value_key}'"
        )

    # Exact (or effectively exact) match short-circuits the weighting.
    for distance, value in usable:
        if distance <= _EXACT_MATCH_TOLERANCE_KM:
            return value

    weighted_sum = 0.0
    weight_total = 0.0
    for distance, value in usable:
        weight = 1.0 / (distance ** validated_power)
        weighted_sum += weight * value
        weight_total += weight

    if weight_total == 0.0:
        raise ValueError(
            f"IDW weights summed to zero while interpolating '{value_key}'"
        )

    return weighted_sum / weight_total
