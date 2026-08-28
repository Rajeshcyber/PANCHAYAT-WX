"""
Geographic distance utilities for the Panchayat-level Weather
Downscaling Engine.

Implements the Haversine formula for great-circle distance between
two latitude/longitude points on Earth. No external dependencies.
"""

import math

# Mean radius of the Earth in kilometres (WGS-84 mean radius).
EARTH_RADIUS_KM = 6371.0088


def _validate_latitude(value: float, label: str) -> None:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be numeric, got {type(value).__name__}")
    if math.isnan(value) or math.isinf(value):
        raise ValueError(f"{label} must be a finite number, got {value}")
    if not (-90.0 <= value <= 90.0):
        raise ValueError(f"{label} must be between -90 and 90 degrees, got {value}")


def _validate_longitude(value: float, label: str) -> None:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{label} must be numeric, got {type(value).__name__}")
    if math.isnan(value) or math.isinf(value):
        raise ValueError(f"{label} must be a finite number, got {value}")
    if not (-180.0 <= value <= 180.0):
        raise ValueError(f"{label} must be between -180 and 180 degrees, got {value}")


def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Compute the great-circle distance between two points on Earth
    using the Haversine formula.

    Args:
        lat1: Latitude of point 1, in decimal degrees (-90 to 90).
        lon1: Longitude of point 1, in decimal degrees (-180 to 180).
        lat2: Latitude of point 2, in decimal degrees (-90 to 90).
        lon2: Longitude of point 2, in decimal degrees (-180 to 180).

    Returns:
        Distance between the two points in kilometres.

    Raises:
        ValueError: If any coordinate is missing, non-numeric, or
            outside its valid range.
    """
    _validate_latitude(lat1, "lat1")
    _validate_longitude(lon1, "lon1")
    _validate_latitude(lat2, "lat2")
    _validate_longitude(lon2, "lon2")

    # Convert decimal degrees to radians.
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    )
    # Clamp for floating point safety before asin.
    a = min(1.0, max(0.0, a))
    c = 2.0 * math.asin(math.sqrt(a))

    return EARTH_RADIUS_KM * c
