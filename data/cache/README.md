# data/cache/

This directory holds two different kinds of files. Neither is committed to
git (see `.gitignore`).

## 1. Administrative hierarchy datasets: `lgd_<state_slug>.json`

Read by `backend/administration/admin_client.py`. **Not provided in this
repo** -- no panchayat data is fabricated here. To create one:

1. Obtain the official LGD "District wise Development Blocks and Mapped
   Gram Panchayats/TLB" report for your state from
   https://lgdirectory.gov.in/rptConsolidateBlockGramPanchayat.do (or the
   NAPIX LGD web service, if your organisation has NAPIX access:
   https://dev.napix.gov.in/nic/lgd/) as a CSV.
2. Convert it:
   ```bash
   python scripts/convert_lgd_export.py \
       --input /path/to/downloaded_export.csv \
       --state "Andhra Pradesh" \
       --district-column "District Name" \
       --mandal-column "Block Name" \
       --panchayat-column "Panchayat Name" \
       --output data/cache/lgd_andhra_pradesh.json
   ```
   (Adjust the `--*-column` flags to match the actual header names in your
   export -- they vary between LGD report types.)

Resulting schema:

```json
{
  "state": "Andhra Pradesh",
  "source": "Local Government Directory (LGD), Ministry of Panchayati Raj",
  "retrieved_at": "2026-08-28",
  "districts": {
    "Krishna": {
      "mandals": {
        "<Mandal Name>": ["<Panchayat Name>", "..."]
      }
    }
  }
}
```

`GET /api/districts` derives its list directly from whichever
`lgd_*.json` files are present here -- there is no separate hardcoded
district list to keep in sync.

## 2. Weather response cache: `weather_<state>_<district>.json`

Written automatically by `backend/cache.py` / `weather_retriever.py` to
avoid repeatedly hitting the IMD API. Entries expire after 15 minutes and
are safe to delete at any time. These files never contain credentials --
only the already-normalized weather response.
