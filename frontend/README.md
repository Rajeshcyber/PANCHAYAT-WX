# PANCHAYAT-WX — Frontend (Vite + React + TypeScript)

A rebuild of the original vanilla-JS prototype (`index.html` +
ES modules) as a proper Vite + React + TypeScript app, preserving the
existing visual design 1:1 (same CSS tokens, colors, layout, typography)
while moving the UI into React components with real state management.

## Run it

```bash
npm install
npm run dev
```

Then open **http://localhost:5173**. Separately, make sure the FastAPI
backend is running (`uvicorn backend.main:app --reload --port 8000`) —
`http://127.0.0.1:8000` is the default the frontend expects.

```bash
npm run build
```

builds a production bundle (runs `tsc -b` first, so it also serves as a
type-check).

## Configuring the API base URL

Set `VITE_API_BASE_URL` in a `.env` file (copy `.env.example`) or in
your shell environment. If unset, `src/config.ts` falls back to
`http://127.0.0.1:8000` for local development.

## Structure

```text
frontend/
├── index.html
├── vite.config.ts
├── tsconfig*.json
├── .env.example
├── src/
│   ├── main.tsx            — React entry point
│   ├── App.tsx              — top-level state, wires everything together
│   ├── config.ts            — API_BASE_URL / DATA_MODE
│   ├── types.ts             — shared TS types
│   ├── components/
│   │   ├── Header.tsx
│   │   ├── Sidebar.tsx
│   │   ├── LocationSelector.tsx
│   │   ├── WeatherResult.tsx
│   │   ├── MapPanel.tsx
│   │   ├── HowItWorks.tsx        — IDW explanation flow diagram
│   │   ├── PrototypeNotice.tsx   — synthetic-data notice
│   │   ├── DemoFallbackBanner.tsx
│   │   ├── Toast.tsx
│   │   └── Icons.tsx        — inline SVG icon set (no icon library)
│   ├── data/
│   │   └── locations.ts     — location hierarchy + coordinate lookup
│   ├── services/
│   │   └── weatherService.ts — the ONLY module that calls fetch()
│   └── styles/
│       └── main.css          — copied verbatim from the original build
└── README.md
```

## One assumption worth confirming

The `/api/downscale` **request** schema wasn't available to this build
(`backend/downscaling/schemas.py` was not part of what was shared).
`weatherService.ts` currently POSTs:

```json
{ "panchayat": "...", "mandal": "...", "district": "...", "state": "...", "latitude": 16.15, "longitude": 80.95 }
```

Check this against `http://127.0.0.1:8000/docs` and adjust
`buildRequestPayload()` in `src/services/weatherService.ts` if the real
schema differs — it's the only place that would need to change.

## What was and wasn't verified in this build

This sandbox has **no outbound network access**, so `npm install` could
not be run here, which means `npm run dev` and `npm run build` could
not actually be executed or verified in this environment either. What
*was* done instead:

- Every `.tsx`/`.ts` file was checked with a standalone `tsc` (globally
  available in this sandbox, run with `--ignoreConfig` against the
  actual project's `--jsx react-jsx`/`--module esnext`/
  `--moduleResolution bundler` flags) to catch real syntax errors. To
  confirm this check actually works (and isn't silently passing), an
  intentional type error was injected into `App.tsx`, confirmed to be
  caught, then reverted. The only errors reported across the whole
  codebase were "cannot find module 'react'" / missing JSX type
  declarations — expected since `node_modules` doesn't exist yet — with
  zero unexplained syntax errors.
- The CSS was copied verbatim from the working original build.
- The component logic (state flow, service layer, error/loading states)
  mirrors the original vanilla-JS version line-for-line in behavior.

**Not verified:** an actual `npm install && npm run dev && npm run
build` pass, and the real integration against your FastAPI backend and
its actual `/api/downscale` request schema. Please run those on your
machine before the demo — see "One assumption worth confirming" above
in particular.
