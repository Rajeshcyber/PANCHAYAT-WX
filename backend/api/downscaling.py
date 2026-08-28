"""
FastAPI router exposing the existing Panchayat-level Weather
Downscaling Engine (backend/downscaling/) as an HTTP endpoint.

This router is a thin adapter ONLY. It validates the incoming
request shape and calls the already-existing downscale_weather().
No interpolation math, distance calculation, or weighting logic
lives here -- that all stays in backend/downscaling/idw.py and
backend/downscaling/distance.py, both of which are unmodified.

Flow:
    Client
      -> this router (backend/api/downscaling.py)
      -> downscale_weather()   (backend/downscaling/downscaler.py)
      -> idw_interpolate()     (backend/downscaling/idw.py, unmodified)
      -> response

This is still a prototype endpoint: the caller supplies the
observations directly (synthetic or otherwise). It does not call the
IMD API or the LGD retriever itself, and it does not use machine
learning.
"""

from typing import List

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.downscaling.downscaler import downscale_weather
from backend.downscaling.schemas import (
    DownscaledWeather,
    PanchayatLocation,
    WeatherObservation,
)

router = APIRouter(prefix="/api", tags=["downscaling"])


class DownscaleRequest(BaseModel):
    """Request body for POST /api/downscale."""

    panchayat: PanchayatLocation
    observations: List[WeatherObservation]


@router.post(
    "/downscale",
    response_model=DownscaledWeather,
    summary="Downscale coarse weather observations to a Panchayat",
    description=(
        "Estimate weather at a single Panchayat's location from a set "
        "of coarser station/district observations, using the existing "
        "IDW-based downscaling engine (backend/downscaling/). "
        "Prototype only: observations must be supplied by the caller; "
        "this does not yet call IMD/LGD directly, and uses no ML."
    ),
)
def downscale(request: DownscaleRequest) -> DownscaledWeather:
    """
    Downscale the given observations to the given Panchayat location.

    Raises:
        HTTPException(422): if the downscaling engine has no usable
            observations for any weather variable (see
            downscale_weather() / idw_interpolate() for the exact
            validation and skip rules -- unchanged here).
    """
    try:
        return downscale_weather(request.panchayat, request.observations)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
