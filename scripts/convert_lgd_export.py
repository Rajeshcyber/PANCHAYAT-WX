#!/usr/bin/env python3
"""
convert_lgd_export.py -- convert an official LGD CSV export into the
internal JSON schema read by `backend/administration/admin_client.py`.

This does NOT fabricate any data. It only reorganizes a CSV you have
already downloaded yourself from an official source, e.g.:

  - Local Government Directory (LGD) "District wise Development Blocks and
    Mapped Gram Panchayats/TLB" report:
    https://lgdirectory.gov.in/rptConsolidateBlockGramPanchayat.do
    (select your state; export/copy the resulting table to CSV)

  - or the equivalent NAPIX LGD web service response, once your
    organisation has NAPIX access: https://dev.napix.gov.in/nic/lgd/

Because column headers differ slightly between LGD's various report
exports, this script takes the column names as command-line arguments
instead of guessing them.

Usage:
    python scripts/convert_lgd_export.py \\
        --input downloaded_lgd_export.csv \\
        --state "Andhra Pradesh" \\
        --district-column "District Name" \\
        --mandal-column "Block Name" \\
        --panchayat-column "Panchayat Name" \\
        --output data/cache/lgd_andhra_pradesh.json

Output schema (see data/cache/README.md for full details):
{
  "state": "Andhra Pradesh",
  "source": "Local Government Directory (LGD), Ministry of Panchayati Raj",
  "retrieved_at": "<today's date, informational only>",
  "districts": {
    "<District Name>": {
      "mandals": {
        "<Mandal Name>": ["<Panchayat Name>", ...]
      }
    }
  }
}
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from datetime import date
from pathlib import Path


def convert(
    input_path: Path,
    state: str,
    district_column: str,
    mandal_column: str,
    panchayat_column: str,
) -> dict:
    districts: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))

    with input_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing_columns = {district_column, mandal_column, panchayat_column} - set(reader.fieldnames or [])
        if missing_columns:
            raise SystemExit(
                f"Column(s) not found in {input_path}: {sorted(missing_columns)}. "
                f"Columns present: {reader.fieldnames}"
            )

        for row in reader:
            district = (row.get(district_column) or "").strip()
            mandal = (row.get(mandal_column) or "").strip()
            panchayat = (row.get(panchayat_column) or "").strip()
            if not (district and mandal and panchayat):
                continue  # skip incomplete rows rather than inventing values
            if panchayat not in districts[district][mandal]:
                districts[district][mandal].append(panchayat)

    return {
        "state": state,
        "source": "Local Government Directory (LGD), Ministry of Panchayati Raj",
        "retrieved_at": date.today().isoformat(),
        "districts": {
            district_name: {"mandals": dict(mandals)}
            for district_name, mandals in districts.items()
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", required=True, type=Path, help="Path to the downloaded LGD CSV export")
    parser.add_argument("--state", required=True, help="State name, e.g. 'Andhra Pradesh'")
    parser.add_argument("--district-column", required=True, help="CSV column name holding the district")
    parser.add_argument("--mandal-column", required=True, help="CSV column name holding the mandal/block")
    parser.add_argument("--panchayat-column", required=True, help="CSV column name holding the panchayat")
    parser.add_argument("--output", required=True, type=Path, help="Where to write the converted JSON")
    args = parser.parse_args()

    result = convert(
        args.input, args.state, args.district_column, args.mandal_column, args.panchayat_column
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    n_districts = len(result["districts"])
    n_mandals = sum(len(d["mandals"]) for d in result["districts"].values())
    n_panchayats = sum(
        len(p) for d in result["districts"].values() for p in d["mandals"].values()
    )
    print(
        f"Wrote {args.output}: {n_districts} district(s), {n_mandals} mandal(s), "
        f"{n_panchayats} panchayat(s)."
    )


if __name__ == "__main__":
    main()
