// Prototype location hierarchy for the Phase 2 demo.
//
// The backend's administrative retriever (LGD) is real but blocked (no
// cached dataset / no public API yet), and this frontend deliberately
// never calls an /api/administration-style endpoint per the Phase 2
// constraints. This hierarchy provides prototype coordinates for
// Krishna District demo panchayats.

import type { Coordinates, LocationSelection } from '../types';
import { SAMPLE_PANCHAYATS, type SamplePanchayat } from './samplePanchayats';

export { SAMPLE_PANCHAYATS, type SamplePanchayat };

export interface PanchayatEntry extends Coordinates {}

export interface MandalEntry {
  panchayats: Record<string, PanchayatEntry>;
}

export type DistrictEntry = Record<string, MandalEntry>;
export type StateEntry = Record<string, DistrictEntry>;

// Construct Krishna mandals and panchayats from SAMPLE_PANCHAYATS
const krishnaMandals: DistrictEntry = {};
for (const p of SAMPLE_PANCHAYATS) {
  krishnaMandals[p.name] = {
    panchayats: {
      [p.name]: {
        latitude: p.latitude,
        longitude: p.longitude,
      },
    },
  };
}

export const LOCATION_TREE: Record<string, StateEntry> = {
  'Andhra Pradesh': {
    Krishna: krishnaMandals,
  },
};

export const DEFAULT_SELECTION: LocationSelection = {
  state: 'Andhra Pradesh',
  district: 'Krishna',
  mandal: 'Challapalli',
  panchayat: 'Challapalli',
};

export function getCoordinates(
  state: string,
  district: string,
  mandal: string,
  panchayat: string
): Coordinates | null {
  const treeCoords = LOCATION_TREE[state]?.[district]?.[mandal]?.panchayats?.[panchayat];
  if (treeCoords) {
    return treeCoords;
  }

  const sampleMatch = SAMPLE_PANCHAYATS.find(
    (p) => p.name.toLowerCase() === panchayat.toLowerCase()
  );
  if (sampleMatch) {
    return { latitude: sampleMatch.latitude, longitude: sampleMatch.longitude };
  }

  return null;
}
