"""
LGDDatasetClient -- loads the administrative hierarchy (State -> District ->
Mandal/Sub-District -> Panchayat) from a locally cached copy of the official
Local Government Directory (LGD) dataset.

WHY NOT A LIVE API? (blocker, documented per project rules)
-------------------------------------------------------------
The official source is the Local Government Directory, Ministry of
Panchayati Raj: https://lgdirectory.gov.in

LGD's own homepage states that programmatic access ("Web Services") is
provided through NAPIX, the Government of India API exchange:
    https://dev.napix.gov.in/nic/lgd/

NAPIX access requires organisation-level registration and approval; there
is no public, unauthenticated JSON endpoint. The citizen-facing report
pages on lgdirectory.gov.in (e.g. rptConsolidateBlockGramPanchayat.do,
which is literally the "Block-wise mapped Gram Panchayats" report --
exactly our Mandal -> Panchayat hierarchy) are session/CSRF-token protected
HTML reports intended for interactive browsing, not a stable machine API,
so this client does not scrape them.

Per project rules ("If an official API is unavailable or authentication is
required, design the client so that a downloaded official dataset can be
loaded from data/ or data/cache/"), this client instead reads a local JSON
file that YOU produce by:

  1. Downloading the official LGD report "LGD Codes of District wise
     Development Blocks and Mapped Gram Panchayats/TLB" (or the
     NAPIX LGD API response, if/when your organisation has NAPIX access)
     for the district(s) you need.
  2. Running `scripts/convert_lgd_export.py` to convert that export into
     the internal schema documented in `data/cache/README.md`.

This client NEVER fabricates panchayat names -- if the dataset file for a
requested state is missing, it raises `AdminDataUnavailableError` with
instructions instead of returning invented data.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Optional

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "cache"


class AdminDataUnavailableError(Exception):
    """Raised when no official administrative dataset is available for a state."""


class LGDDatasetClient:
    """
    Responsibility boundary: this class only knows how to locate and load
    the raw cached dataset file(s) from disk. Filtering by district and
    normalizing into the API response schema happens in
    `admin_retriever.py`.
    """

    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = Path(data_dir) if data_dir else Path(
            os.getenv("LGD_DATA_DIR", str(DEFAULT_DATA_DIR))
        )

    def _dataset_path_for_state(self, state: str) -> Path:
        slug = state.strip().lower().replace(" ", "_")
        return self.data_dir / f"lgd_{slug}.json"

    def load_state_dataset(self, state: str) -> dict:
        """
        Loads the raw (already-converted, see scripts/convert_lgd_export.py)
        dataset for a state.

        Expected file: data/cache/lgd_<state_slug>.json, schema:
        {
          "state": "Andhra Pradesh",
          "source": "Local Government Directory (LGD), Ministry of Panchayati Raj",
          "retrieved_at": "2026-08-28",
          "districts": {
            "Krishna": {
              "mandals": {
                "<Mandal Name>": ["<Panchayat Name>", ...]
              }
            }
          }
        }
        See data/cache/README.md for the full schema and how to produce this
        file from an official LGD export.
        """
        path = self._dataset_path_for_state(state)
        if not path.exists():
            raise AdminDataUnavailableError(
                f"No cached administrative dataset found for state '{state}' "
                f"(expected at {path}). Download the official LGD report and "
                "convert it with scripts/convert_lgd_export.py -- see "
                "data/cache/README.md for exact steps. Real NAPIX API access "
                "requires organisation registration at "
                "https://dev.napix.gov.in/nic/lgd/."
            )

        try:
            with path.open("r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError) as exc:
            raise AdminDataUnavailableError(
                f"Cached administrative dataset at {path} could not be read: {exc}"
            ) from exc

    def list_available_states(self) -> list[str]:
        if not self.data_dir.exists():
            return []
        states = []
        for path in sorted(self.data_dir.glob("lgd_*.json")):
            try:
                with path.open("r", encoding="utf-8") as f:
                    data = json.load(f)
                states.append(data.get("state", path.stem.removeprefix("lgd_")))
            except (OSError, json.JSONDecodeError):
                continue
        return states
