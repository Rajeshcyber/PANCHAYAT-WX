// PANCHAYAT-WX frontend configuration.
//
// API_BASE_URL is read from VITE_API_BASE_URL (see .env.example), with
// the local FastAPI dev server as the fallback so the app works out of
// the box with no .env file present.

export const API_BASE_URL: string = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

// Central place documenting current data provenance. A future phase
// flips these over to real IMD/LGD sources — nothing else in the
// frontend should need to change when that happens.
export const DATA_MODE = {
  weather: 'PROTOTYPE',
  method: 'IDW',
} as const;
