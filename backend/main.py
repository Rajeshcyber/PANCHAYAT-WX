
"""
PANCHAYAT-WX FastAPI application.

Endpoints:
    GET  /                              Health check
    GET  /api/weather/{district}        Weather Retriever (IMD)
    GET  /api/administration/{district} Administrative Retriever (LGD)
    GET  /api/district/{district}       Combined weather + administration
    GET  /api/districts                 Available districts
    POST /api/downscale                 Panchayat weather downscaling
"""

from __future__ import annotations

import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse

from backend.api.downscaling import router as downscaling_router

load_dotenv()

from backend.administration.admin_retriever import (  # noqa: E402
    AdministrationDataUnavailable,
    AdminRetriever,
)

from backend.weather.weather_retriever import (  # noqa: E402
    WeatherDataUnavailable,
    WeatherRetriever,
)


DEFAULT_STATE = os.getenv("DEFAULT_STATE", "Andhra Pradesh")


app = FastAPI(
    title="PANCHAYAT-WX",
    description=(
        "Weather and administrative data service for "
        "Panchayat-level weather downscaling. "
        "The service provides independent IMD weather retrieval, "
        "LGD administrative retrieval, and an IDW-based "
        "Panchayat weather downscaling prototype."
    ),
    version="0.1.0",
)


weather_retriever = WeatherRetriever()
admin_retriever = AdminRetriever()


# -------------------------------------------------------------------
# Downscaling Router
# -------------------------------------------------------------------

app.include_router(downscaling_router)


# -------------------------------------------------------------------
# Health
# -------------------------------------------------------------------

@app.get("/")
def health() -> dict:
    return {
        "project": "PANCHAYAT-WX",
        "status": "running",
    }


# -------------------------------------------------------------------
# Weather Retriever
# -------------------------------------------------------------------

@app.get("/api/weather/{district}")
def get_weather(
    district: str,
    state: str = Query(default=DEFAULT_STATE),
) -> dict:
    try:
        return weather_retriever.get_district_weather(
            state=state,
            district=district,
        )

    except WeatherDataUnavailable as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc


# -------------------------------------------------------------------
# Administrative Retriever
# -------------------------------------------------------------------

@app.get("/api/administration/{district}")
def get_administration(
    district: str,
    state: str = Query(default=DEFAULT_STATE),
) -> dict:
    try:
        return admin_retriever.get_administration(
            state=state,
            district=district,
        )

    except AdministrationDataUnavailable as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc


# -------------------------------------------------------------------
# Combined District Endpoint
# -------------------------------------------------------------------

@app.get("/api/district/{district}")
def get_district(
    district: str,
    state: str = Query(default=DEFAULT_STATE),
) -> dict:
    """
    Calls weather and administration retrievers independently.

    If either retriever fails, the error is reported inline instead
    of substituting fabricated data.
    """

    result: dict = {
        "district": district,
        "weather": {},
        "administration": {},
    }

    errors: dict = {}

    # Weather
    try:
        result["weather"] = weather_retriever.get_district_weather(
            state=state,
            district=district,
        )

    except WeatherDataUnavailable as exc:
        errors["weather"] = str(exc)

    # Administration
    try:
        result["administration"] = admin_retriever.get_administration(
            state=state,
            district=district,
        )

    except AdministrationDataUnavailable as exc:
        errors["administration"] = str(exc)

    if errors:
        result["errors"] = errors

    return result


# -------------------------------------------------------------------
# District List
# -------------------------------------------------------------------

@app.get("/api/districts")
def list_districts(
    state: str = Query(default=DEFAULT_STATE),
) -> dict:
    """
    Returns districts available in the cached LGD dataset.
    """

    try:
        districts = admin_retriever.list_districts(
            state=state,
        )

    except AdministrationDataUnavailable:
        districts = []

    return {
        "state": state,
        "districts": districts,
    }


# -------------------------------------------------------------------
# Global Error Handler
# -------------------------------------------------------------------

@app.exception_handler(Exception)
async def unhandled_exception_handler(request, exc):  # pragma: no cover
    """
    Last-resort error handler.

    Never expose internal errors, credentials, or implementation
    details to API clients.
    """

    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
        },
    )