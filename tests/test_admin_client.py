"""
Tests for LGDDatasetClient. Uses ONLY the fictional fixture in
tests/fixtures/ -- never touches the real data/cache/ directory or any
real government data.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from backend.administration.admin_client import (
    AdminDataUnavailableError,
    LGDDatasetClient,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def test_loads_existing_state_dataset():
    client = LGDDatasetClient(data_dir=FIXTURES_DIR)
    # fixtures/lgd_test_state.json -> slug "test_state" won't match unless
    # we look it up by the exact slugified filename, so use the real slug.
    dataset = client.load_state_dataset("test state")
    assert dataset["districts"]["Test District"]["mandals"]["Test Mandal One"] == [
        "Test Panchayat Alpha",
        "Test Panchayat Beta",
    ]


def test_missing_state_raises_clear_error(tmp_path):
    client = LGDDatasetClient(data_dir=tmp_path)
    with pytest.raises(AdminDataUnavailableError) as exc_info:
        client.load_state_dataset("Nowhere")
    assert "No cached administrative dataset" in str(exc_info.value)


def test_list_available_states():
    client = LGDDatasetClient(data_dir=FIXTURES_DIR)
    states = client.list_available_states()
    assert any("Test State" in s for s in states)
