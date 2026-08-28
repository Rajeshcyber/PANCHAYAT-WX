"""
Tests for AdminRetriever, using the fictional test fixture.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from backend.administration.admin_client import LGDDatasetClient
from backend.administration.admin_retriever import (
    AdministrationDataUnavailable,
    AdminRetriever,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture()
def retriever():
    client = LGDDatasetClient(data_dir=FIXTURES_DIR)
    return AdminRetriever(client=client)


def test_get_administration_normalizes_structure(retriever):
    result = retriever.get_administration("test state", "Test District")
    assert result["district"] == "Test District"
    mandal_names = {m["name"] for m in result["mandals"]}
    assert mandal_names == {"Test Mandal One", "Test Mandal Two"}

    mandal_one = next(m for m in result["mandals"] if m["name"] == "Test Mandal One")
    panchayat_names = {p["name"] for p in mandal_one["panchayats"]}
    assert panchayat_names == {"Test Panchayat Alpha", "Test Panchayat Beta"}
    assert mandal_one["panchayats"][0]["latitude"] is None


def test_unknown_district_raises_with_available_list(retriever):
    with pytest.raises(AdministrationDataUnavailable) as exc_info:
        retriever.get_administration("test state", "Nonexistent District")
    assert "Test District" in str(exc_info.value)


def test_unknown_state_raises(retriever):
    with pytest.raises(AdministrationDataUnavailable):
        retriever.get_administration("Nowhere", "Anything")


def test_list_districts(retriever):
    assert retriever.list_districts("test state") == ["Test District"]
