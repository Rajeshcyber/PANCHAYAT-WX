import { PinIcon, MapIcon, BuildingIcon, LeafIcon } from './Icons';
import type { LocationSelection } from '../types';

// Stylized, non-georeferenced layout inspired by the district's real
// relative geography — this is explicitly a prototype visualization,
// not a real map (no map library dependency added, per the Phase 2
// scope constraints).
const REGION_LABELS = [
  { name: 'Vijayawada', top: '14%', left: '10%' },
  { name: 'Gudivada', top: '10%', left: '68%' },
  { name: 'Machilipatnam', top: '58%', left: '82%' },
  { name: 'Avanigadda', top: '80%', left: '18%' },
];

const SYNTHETIC_STATIONS = [
  { top: '30%', left: '38%' },
  { top: '55%', left: '68%' },
  { top: '68%', left: '30%' },
  { top: '22%', left: '58%' },
];

interface MapPanelProps {
  location: (LocationSelection & { latitude: number; longitude: number }) | null;
}

export default function MapPanel({ location }: MapPanelProps) {
  if (!location) {
    return (
      <section className="panel">
        <div className="panel-header">
          <div className="panel-title">
            <PinIcon />
            <div>
              <h3>Panchayat Location</h3>
            </div>
          </div>
        </div>
        <div className="empty-state" style={{ padding: '60px 20px' }}>
          <MapIcon />
          <h4>Map will appear here</h4>
          <p>Fetch a weather reading to see the panchayat's prototype location panel.</p>
        </div>
      </section>
    );
  }

  const { panchayat, mandal, district, state, latitude, longitude } = location;

  return (
    <section className="panel">
      <div className="panel-header">
        <div className="panel-title">
          <PinIcon />
          <div>
            <h3>Panchayat Location</h3>
          </div>
        </div>
        <span className="tag tag-proto">Prototype</span>
      </div>

      <div className="map-canvas">
        <div className="map-grid-overlay" />
        {REGION_LABELS.map((r) => (
          <span className="map-region-label" style={{ top: r.top, left: r.left }} key={r.name}>
            {r.name}
          </span>
        ))}
        {SYNTHETIC_STATIONS.map((s, i) => (
          <span className="map-station" style={{ top: s.top, left: s.left }} title="Synthetic weather station" key={i} />
        ))}
        <div className="map-marker" style={{ top: '44%', left: '50%' }}>
          <svg className="map-marker-pin" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path
              d="M12 22s8-7.2 8-13A8 8 0 0 0 4 9c0 5.8 8 13 8 13Z"
              fill="#c65a2e"
              stroke="#7a2f14"
              strokeWidth="0.8"
            />
            <circle cx="12" cy="9" r="2.8" fill="#fff" />
          </svg>
          <span className="map-marker-label">{panchayat}</span>
        </div>
        <span className="map-watermark">Synthetic region</span>
        <span className="coord-readout">
          {latitude.toFixed(4)}° N, {longitude.toFixed(4)}° E
        </span>
      </div>

      <div className="location-details">
        <div className="location-detail-item">
          <BuildingIcon />
          <span>
            <span className="detail-label">Panchayat</span>
            <span className="detail-value">{panchayat}</span>
          </span>
        </div>
        <div className="location-detail-item">
          <LeafIcon />
          <span>
            <span className="detail-label">District</span>
            <span className="detail-value">{district}</span>
          </span>
        </div>
        <div className="location-detail-item">
          <MapIcon />
          <span>
            <span className="detail-label">Mandal</span>
            <span className="detail-value">{mandal}</span>
          </span>
        </div>
        <div className="location-detail-item">
          <PinIcon />
          <span>
            <span className="detail-label">State</span>
            <span className="detail-value">{state}</span>
          </span>
        </div>
      </div>
    </section>
  );
}
