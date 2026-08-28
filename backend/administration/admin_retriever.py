"""
AdminRetriever -- application-level retrieval + normalization for the
administrative hierarchy (State -> District -> Mandal -> Panchayat).

Responsibility boundary: accepts district/state input, calls
`LGDDatasetClient` for the raw cached dataset, and normalizes it into our
internal response schema. Never touches HTTP or the filesystem directly
beyond delegating to the client.
"""

from __future__ import annotations

from typing import Optional

from backend.administration.admin_client import (
    AdminDataUnavailableError,
    LGDDatasetClient,
)


class AdministrationDataUnavailable(Exception):
    """Raised when the requested state/district is not present in the cached dataset."""


def _empty_administration_response(state: str, district: str) -> dict:
    return {"state": state, "district": district, "mandals": []}


class AdminRetriever:
    def __init__(self, client: Optional[LGDDatasetClient] = None):
        self.client = client or LGDDatasetClient()

    def get_administration(self, state: str, district: str) -> dict:
        try:
            dataset = self.client.load_state_dataset(state)
        except AdminDataUnavailableError as exc:
            raise AdministrationDataUnavailable(str(exc)) from exc

        districts = dataset.get("districts", {})
        district_data = None
        for name, data in districts.items():
            if name.strip().casefold() == district.strip().casefold():
                district_data = data
                break

        if district_data is None:
            available = ", ".join(sorted(districts.keys())) or "(none cached)"
            raise AdministrationDataUnavailable(
                f"District '{district}' not found in the cached dataset for "
                f"'{state}'. Districts currently available: {available}."
            )

        mandals = []
        for mandal_name, panchayats in district_data.get("mandals", {}).items():
            mandal_entry = {"name": mandal_name, "panchayats": []}
            for panchayat in panchayats:
                if isinstance(panchayat, str):
                    mandal_entry["panchayats"].append(
                        {"name": panchayat, "latitude": None, "longitude": None}
                    )
                else:
                    # Allow richer entries ({"name": ..., "latitude": ..., "longitude": ...})
                    mandal_entry["panchayats"].append(
                        {
                            "name": panchayat.get("name"),
                            "latitude": panchayat.get("latitude"),
                            "longitude": panchayat.get("longitude"),
                        }
                    )
            mandals.append(mandal_entry)

        return {"state": state, "district": district, "mandals": mandals}

    def list_districts(self, state: str) -> list[str]:
        try:
            dataset = self.client.load_state_dataset(state)
        except AdminDataUnavailableError as exc:
            raise AdministrationDataUnavailable(str(exc)) from exc
        return sorted(dataset.get("districts", {}).keys())
