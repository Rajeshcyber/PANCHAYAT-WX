// Service layer: the ONLY module in this frontend allowed to know about
// backend URLs or HTTP details. UI components never call fetch()
// directly — they call getPanchayatWeather() and get back a normalized
// result or a thrown WeatherServiceError.
//
// NOTE ON REQUEST SCHEMA: backend/downscaling/schemas.py was not
// available to this build, so the /api/downscale request payload below
// is a reasonable best guess (panchayat name + full location hierarchy
// + coordinates, matching the fields the response itself echoes back).
// Confirm against http://127.0.0.1:8000/docs and adjust
// buildRequestPayload() below if the real schema differs — it's the
// single place that would need to change.

import { API_BASE_URL } from '../config';
import type { LocationSelection, WeatherResult } from '../types';

export type WeatherServiceErrorCause = 'network' | 'http' | 'invalid-response' | 'unknown';

export class WeatherServiceError extends Error {
  status: number | null;
  cause: WeatherServiceErrorCause;

  constructor(
    message: string,
    { status = null, cause = 'unknown' }: { status?: number | null; cause?: WeatherServiceErrorCause } = {}
  ) {
    super(message);
    this.name = 'WeatherServiceError';
    this.status = status;
    this.cause = cause;
  }
}

interface WeatherRequest extends LocationSelection {
  latitude: number;
  longitude: number;
}

// Synthetic weather station observations for Krishna District, matching
// backend/data/prototype/krishna_observations.json for prototype downscaling.
export const DEFAULT_OBSERVATIONS = [
  {
    latitude: 16.5062,
    longitude: 80.6480,
    temperature: 34.2,
    rainfall: 8.5,
    humidity: 62.0,
    wind_speed: 14.0,
  },
  {
    latitude: 16.4325,
    longitude: 80.9970,
    temperature: 33.5,
    rainfall: 12.0,
    humidity: 68.0,
    wind_speed: 13.2,
  },
  {
    latitude: 16.1875,
    longitude: 81.1389,
    temperature: 31.8,
    rainfall: 18.4,
    humidity: 78.0,
    wind_speed: 19.6,
  },
  {
    latitude: 16.0167,
    longitude: 80.9167,
    temperature: 32.1,
    rainfall: 15.9,
    humidity: 76.5,
    wind_speed: 20.3,
  },
  {
    latitude: 16.7889,
    longitude: 80.8459,
    temperature: 35.0,
    rainfall: 5.2,
    humidity: 55.0,
    wind_speed: 10.8,
  },
  {
    latitude: 16.8964,
    longitude: 80.0999,
    temperature: 35.6,
    rainfall: 4.0,
    humidity: 51.0,
    wind_speed: 9.5,
  },
];

function buildRequestPayload({ panchayat, latitude, longitude }: WeatherRequest) {
  return {
    panchayat: {
      name: panchayat,
      latitude,
      longitude,
    },
    observations: DEFAULT_OBSERVATIONS,
  };
}

function normalizeWeatherResponse(raw: Record<string, unknown>): WeatherResult {
  // Keep backend field names as-is (per spec) rather than renaming —
  // this just validates shape and coerces numeric types defensively.
  const required = [
    'panchayat',
    'latitude',
    'longitude',
    'temperature',
    'rainfall',
    'humidity',
    'wind_speed',
    'method',
    'source',
  ];
  const missing = required.filter((key) => !(key in raw));
  if (missing.length > 0) {
    throw new WeatherServiceError(`Backend response is missing expected field(s): ${missing.join(', ')}`, {
      cause: 'invalid-response',
    });
  }
  return {
    panchayat: String(raw.panchayat),
    latitude: Number(raw.latitude),
    longitude: Number(raw.longitude),
    temperature: Number(raw.temperature),
    rainfall: Number(raw.rainfall),
    humidity: Number(raw.humidity),
    wind_speed: Number(raw.wind_speed),
    method: String(raw.method),
    source: String(raw.source),
  };
}

/**
 * Calls POST /api/downscale for the given location and returns a
 * normalized weather result. Throws WeatherServiceError on any failure
 * (network, non-2xx, or malformed response) with a `cause` the UI
 * layer can use to pick a message.
 */
export async function getPanchayatWeather(location: WeatherRequest): Promise<WeatherResult> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/api/downscale`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(buildRequestPayload(location)),
    });
  } catch {
    throw new WeatherServiceError('Unable to reach the PANCHAYAT-WX backend. Please check that it is running.', {
      cause: 'network',
    });
  }

  if (!response.ok) {
    let detail = '';
    try {
      const body = await response.json();
      detail = body?.detail ?? '';
    } catch {
      // response body wasn't JSON — ignore, fall back to status text
    }
    throw new WeatherServiceError(detail || `Backend returned an error (HTTP ${response.status}).`, {
      status: response.status,
      cause: 'http',
    });
  }

  let data: Record<string, unknown>;
  try {
    data = await response.json();
  } catch {
    throw new WeatherServiceError('Backend returned an unreadable response.', { cause: 'invalid-response' });
  }

  return normalizeWeatherResponse(data);
}
