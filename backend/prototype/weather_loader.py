"""
Prototype weather observation loader.

Loads the synthetic Krishna weather dataset and converts
the observations into the format expected by the
Panchayat-WX downscaling engine.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    PROJECT_ROOT
    / "data"
    / "prototype"
    / "krishna_observations.json"
)


class PrototypeWeatherDataError(Exception):
    """Raised when the prototype weather dataset is unavailable or invalid."""


def load_krishna_observations() -> list[dict[str, Any]]:
    """
    Load synthetic Krishna weather observations.

    Returns:
        A list of weather observations containing:
        latitude, longitude, temperature, rainfall,
        humidity, and wind_speed.

    Raises:
        PrototypeWeatherDataError:
            If the dataset cannot be loaded or has an
            unexpected structure.
    """

    if not DATASET_PATH.exists():
        raise PrototypeWeatherDataError(
            f"Prototype weather dataset not found: {DATASET_PATH}"
        )

    try:
        with DATASET_PATH.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise PrototypeWeatherDataError(
            f"Unable to read prototype weather dataset: {exc}"
        ) from exc

    if not isinstance(data, dict):
        raise PrototypeWeatherDataError(
            "Prototype weather dataset must contain a JSON object."
        )

    observations = data.get("observations")

    if not isinstance(observations, list):
        raise PrototypeWeatherDataError(
            "Prototype weather dataset must contain an 'observations' list."
        )

    return observations