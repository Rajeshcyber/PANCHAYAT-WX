"""
Integration script for the Panchayat-level Weather Downscaling Engine.

Loads the synthetic Krishna District weather observations and a
handful of Krishna Panchayat locations, runs downscale_weather() for
each Panchayat, and prints the resulting estimates.

This is a prototype demonstration only:
  - Weather observations are synthetic (data/prototype/krishna_observations.json).
  - Panchayat coordinates are synthetic test coordinates, NOT sourced
    from an LGD administrative retriever (data/prototype/krishna_panchayats.json).
  - No IMD API integration, no machine learning.

Run with:
    python -m scripts.run_krishna_downscaling
or:
    python scripts/run_krishna_downscaling.py
"""

import json
import os
import sys

# Allow running this script directly (python scripts/run_krishna_downscaling.py)
# as well as as a module (python -m scripts.run_krishna_downscaling).
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from backend.downscaling.downscaler import downscale_weather  # noqa: E402

DATA_DIR = os.path.join(_PROJECT_ROOT, "data", "prototype")
OBSERVATIONS_PATH = os.path.join(DATA_DIR, "krishna_observations.json")
PANCHAYATS_PATH = os.path.join(DATA_DIR, "krishna_panchayats.json")


def load_observations(path: str = OBSERVATIONS_PATH):
    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    if payload.get("source") != "prototype":
        raise ValueError(
            f"Refusing to use '{path}' as prototype data: "
            f"expected source='prototype', got {payload.get('source')!r}"
        )

    return payload["observations"]


def load_panchayats(path: str = PANCHAYATS_PATH):
    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)
    return payload["panchayats"]


def _fmt(value):
    if value is None:
        return "N/A"
    return f"{value:.2f}"


def print_result(panchayat_name: str, result) -> None:
    print(f"Panchayat        : {panchayat_name}")
    print(f"Latitude         : {result.latitude:.4f}")
    print(f"Longitude        : {result.longitude:.4f}")
    print(f"Est. Temperature : {_fmt(result.temperature)} deg C")
    print(f"Est. Rainfall    : {_fmt(result.rainfall)} mm")
    print(f"Est. Humidity    : {_fmt(result.humidity)} %")
    print(f"Est. Wind Speed  : {_fmt(result.wind_speed)} km/h")
    print(f"Method           : {result.method}")
    print(f"Source           : {result.source}")
    print("-" * 44)


def run() -> None:
    observations = load_observations()
    panchayats = load_panchayats()

    print("=" * 44)
    print("PANCHAYAT-WX :: Krishna District Downscaling")
    print("(PROTOTYPE - synthetic data, not real IMD/AWS observations)")
    print("=" * 44)
    print(f"Loaded {len(observations)} synthetic observation stations")
    print(f"Loaded {len(panchayats)} Panchayat target locations")
    print("-" * 44)

    for panchayat in panchayats:
        result = downscale_weather(panchayat, observations)
        print_result(panchayat["name"], result)


if __name__ == "__main__":
    run()
