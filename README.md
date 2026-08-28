# PANCHAYAT-WX

Data retrieval foundation for **"Downscaling of weather forecast from Block
level to Panchayat level"** -- an agro-meteorological advisory project.

This repository currently implements **only the data retrieval layer**:
two independent retrievers (Weather, Administration) exposed over a small
FastAPI service. No ML / downscaling model is implemented yet -- see
[Current limitations](#current-limitations).

---

## 1. Project purpose

Agro-advisory services need weather information at the **Panchayat**
level, but official forecasts (IMD) are only issued at Block/District
level. Before any downscaling model can be built, the project needs a
reliable way to:

1. Pull official weather data for a district (**Weather Retriever**, IMD).
2. Pull the official administrative hierarchy State -> District -> Mandal
   -> Panchayat (**Administrative Retriever**, LGD), so forecasts can
   eventually be mapped down to individual panchayats.

---

## 2. Architecture

```
PANCHAYAT-WX/
├── backend/
│   ├── main.py                     FastAPI app / routing only
│   ├── cache.py                    tiny TTL file cache (data/cache/)
│   ├── weather/
│   │   ├── imd_client.py           HTTP + auth + error handling (IMD)
│   │   └── weather_retriever.py    normalization, filtering, mock mode
│   └── administration/
│       ├── admin_client.py         loads cached official LGD dataset
│       └── admin_retriever.py      normalization, filtering
├── scripts/
│   └── convert_lgd_export.py       CSV (official LGD export) -> internal JSON
├── data/cache/                     cached datasets + weather responses (gitignored)
├── tests/                          pytest suite, fully mocked, no network/creds
├── requirements.txt
├── .env.example
└── README.md
```

**Modularity rule enforced throughout:** `*_client.py` files only do HTTP /
file I/O + error handling and return raw data. `*_retriever.py` files do
normalization and business logic. Neither talks to FastAPI, and `main.py`
contains no retrieval logic.

---

## 3. Installation

```bash
git clone <this-repo>
cd PANCHAYAT-WX
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

## 4. Virtual environment activation

```bash
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate           # Windows
```

---

## 5. Environment variables

See `.env.example` for the full, commented list. Summary:

| Variable | Purpose | Default |
|---|---|---|
| `IMD_API_KEY` | Credential for the IMD API (see [§8](#8-imd-authentication-requirements)) | *(empty -- required for real data)* |
| `IMD_BASE_URL` | IMD API base URL | `https://api.imd.gov.in/api/v1` |
| `IMD_AUTH_HEADER` | Header name used to send the credential | `Authorization` |
| `IMD_AUTH_SCHEME` | Scheme prefix for the header value | `Bearer` |
| `IMD_TIMEOUT_SECONDS` | HTTP timeout for IMD calls | `10` |
| `USE_MOCK_DATA` | Enable clearly-labeled mock weather responses for local dev | `false` |
| `LGD_DATA_DIR` | Where cached LGD datasets live | `data/cache` |
| `DEFAULT_STATE` | Default state for endpoints if `?state=` is omitted | `Andhra Pradesh` |

`.env` is never committed (`.gitignore`); no credential is ever hardcoded
in source.

---

## 6. Starting the server

```bash
uvicorn backend.main:app --reload --port 8000
```

Then visit `http://127.0.0.1:8000/docs` for interactive Swagger docs.

---

## 7. API endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/` | Health check |
| GET | `/api/weather/{district}?state=...` | Weather Retriever (IMD) |
| GET | `/api/administration/{district}?state=...` | Administrative Retriever (LGD) |
| GET | `/api/district/{district}?state=...` | Calls both retrievers independently |
| GET | `/api/districts?state=...` | Districts available in the cached LGD dataset for `state` |

`state` defaults to `DEFAULT_STATE` (`Andhra Pradesh`) if omitted.

---

## 8. IMD authentication requirements

Real endpoint URLs, parameters and response shapes come directly from the
official reference: https://api.imd.gov.in/public/api_reference.html

**Blocker (verified 2026-08-28):** every IMD endpoint returns **HTTP 401
Unauthorized** without credentials. Registering for credentials at
https://api.imd.gov.in/public/register.php is currently **restricted to
government email domains** (`gov.in`, `nic.in`, `cdot.in`, `cdac.in`,
`nhai.org`, `icar.org.in`) -- there is no public self-service signup.

The API reference does **not** publish the exact header/scheme used once
you do have credentials, so `IMD_AUTH_HEADER` / `IMD_AUTH_SCHEME` are
configurable in `.env` rather than hardcoded guesses. If your organisation
obtains real credentials, set `IMD_API_KEY` (and adjust the header/scheme
if IMD's actual mechanism differs) and the client works against the real
API as-is -- no code changes needed.

Until then, `GET /api/weather/{district}` returns **HTTP 503** with a
message explaining exactly this, instead of fabricated weather data.

---

## 9. Administrative data source

Official source: **Local Government Directory (LGD)**, Ministry of
Panchayati Raj -- https://lgdirectory.gov.in

**Blocker:** LGD's own site states that programmatic "Web Services" access
is provided through **NAPIX**, the Government of India API exchange
(https://dev.napix.gov.in/nic/lgd/), which requires organisation-level
registration and approval -- there is no public unauthenticated JSON API.
The citizen-facing report pages on lgdirectory.gov.in are
session/CSRF-token-protected HTML reports meant for interactive browsing,
not a stable machine API, so this project does not scrape them.

Per the project rules, `admin_client.py` instead loads a **locally cached,
official dataset** from `data/cache/lgd_<state_slug>.json`. To produce one:

1. Download the official LGD report **"District wise Development Blocks
   and Mapped Gram Panchayats/TLB"**
   (https://lgdirectory.gov.in/rptConsolidateBlockGramPanchayat.do -- this
   is literally Mandal -> Panchayat for a chosen district) as CSV, or use
   the equivalent NAPIX LGD response if/when you have NAPIX access.
2. Convert it:
   ```bash
   python scripts/convert_lgd_export.py \
       --input downloaded_export.csv \
       --state "Andhra Pradesh" \
       --district-column "District Name" \
       --mandal-column "Block Name" \
       --panchayat-column "Panchayat Name" \
       --output data/cache/lgd_andhra_pradesh.json
   ```

Full schema documented in `data/cache/README.md`. **No panchayat names are
fabricated anywhere in this codebase** -- if the dataset file is missing,
`GET /api/administration/{district}` returns **HTTP 404** with instructions
instead of invented data.

---

## 10. Example requests/responses

### Health check
```
GET /
```
```json
{"project": "PANCHAYAT-WX", "status": "running"}
```

### Weather -- credentials not configured (current default state)
```
GET /api/weather/Krishna
```
```
HTTP 503
{"detail": "IMD_API_KEY is not configured. Real IMD data cannot be retrieved without it. Register at https://api.imd.gov.in/public/register.php ..."}
```

### Weather -- with `USE_MOCK_DATA=true` (local dev only)
```
GET /api/weather/Krishna
```
```json
{
  "source": "MOCK",
  "state": "Andhra Pradesh",
  "district": "Krishna",
  "observed_at": "2026-08-28T10:00:00+00:00",
  "temperature": 31.5,
  "humidity": 62,
  "rainfall": 4.2,
  "wind_speed": 11.0,
  "forecast": [
    {"day": 1, "max_temp": 33.0, "min_temp": 25.0, "condition": "Partly cloudy (mock)"},
    {"day": 2, "max_temp": 32.5, "min_temp": 24.5, "condition": "Light rain (mock)"}
  ]
}
```
Note the `"source": "MOCK"` -- real responses always say `"source": "IMD"`,
so the two can never be confused downstream.

### Administration -- no dataset cached yet (current default state)
```
GET /api/administration/Krishna
```
```
HTTP 404
{"detail": "No cached administrative dataset found for state 'Andhra Pradesh' (expected at data/cache/lgd_andhra_pradesh.json). Download the official LGD report and convert it with scripts/convert_lgd_export.py ..."}
```

### Administration -- once `data/cache/lgd_andhra_pradesh.json` exists
```
GET /api/administration/Krishna
```
```json
{
  "state": "Andhra Pradesh",
  "district": "Krishna",
  "mandals": [
    {
      "name": "<real Mandal name from your converted LGD export>",
      "panchayats": [
        {"name": "<real Panchayat name>", "latitude": null, "longitude": null}
      ]
    }
  ]
}
```

### Combined
```
GET /api/district/Krishna
```
```json
{
  "district": "Krishna",
  "weather": {},
  "administration": {},
  "errors": {
    "weather": "IMD_API_KEY is not configured. ...",
    "administration": "No cached administrative dataset found for state 'Andhra Pradesh' ..."
  }
}
```
Each retriever is called independently -- one failing never blocks the
other's result.

---

## 11. Tests performed

Run:
```bash
pytest
```

All tests mock HTTP (IMD) and use a fictional fixture dataset
(`tests/fixtures/lgd_test_state.json`, obviously fake names) for the
administration tests -- **no real credentials, real panchayat data, or
network access is required**, per the project's testing rules.

Coverage:
- `tests/test_imd_client.py` -- config error when no API key, successful
  parse, HTTP 401 handling, timeout, connection error, empty body, invalid
  JSON, env-var defaults.
- `tests/test_weather_retriever.py` -- mock mode labeling, config-error
  propagation, normalization/filtering of real (mocked) IMD responses,
  caching behaviour.
- `tests/test_admin_client.py` -- loading a cached dataset, missing-state
  error message, listing available states.
- `tests/test_admin_retriever.py` -- normalization into the API schema,
  unknown-district/unknown-state errors.
- `tests/test_api.py` -- all four FastAPI endpoints, including the 503/404
  error paths and the combined endpoint's partial-failure behaviour.

> Note: this sandbox environment has no outbound network access, so
> `pip install -r requirements.txt` and `pytest` could not be executed
> here to produce a captured run log. Every file was syntax-checked
> (`python -m py_compile`) and the test/implementation logic was traced by
> hand for consistency (mocked call signatures, field names, and expected
> values all match between retrievers and their tests). Please run
> `pytest` yourself after `pip install -r requirements.txt` to get a real
> pass/fail report before relying on this code further.

---

## 12. Current limitations

**REAL DATA vs MOCK/DEVELOPMENT DATA:**

| | Real | Mock |
|---|---|---|
| Weather | Returned when `IMD_API_KEY` is valid; `"source": "IMD"` | Only when `USE_MOCK_DATA=true`; `"source": "MOCK"`, obviously synthetic numbers |
| Administration | Returned when a real converted LGD dataset exists in `data/cache/`; sourced from the official LGD report | **Never fabricated.** The only fake data in the repo is `tests/fixtures/lgd_test_state.json`, used exclusively by unit tests, with names like "Test Panchayat Alpha" that cannot be mistaken for real places |

Known blockers, not yet resolved:

1. **IMD API access is gated behind government-only registration**, and
   the exact auth header/scheme is undocumented publicly. Real weather
   data cannot be pulled until valid credentials (and confirmed
   header/scheme) are available -- see [§8](#8-imd-authentication-requirements).
2. **LGD has no public API.** Real administrative data requires either
   NAPIX access (organisation-level registration) or manually downloading
   and converting an official LGD report per district/state -- see
   [§9](#9-administrative-data-source). This does not scale well past a
   handful of districts without NAPIX access.
3. IMD does not publish a district-name -> station-id lookup for
   temperature/humidity; this project resolves it best-effort via the
   `cityforecast_mapping` endpoint, which may not have an exact match for
   every district capital.
4. Not implemented yet (by design, out of scope for this phase): ML
   downscaling model, satellite/radar processing, crop-disease prediction,
   agro-advisory engine, LLM integration, auth system, a real database,
   Docker/Kubernetes.
