import type { CSSProperties } from 'react';
import { DropletIcon, AlertTriangleIcon, ThermometerIcon, RainIcon, WindIcon, InfoIcon } from './Icons';
import type { LocationSelection, WeatherResult as WeatherResultType } from '../types';

// --accent is a CSS custom property read by .reading-card in main.css to
// tint that card's icon/top-bar; each reading card sets its own.
function accentStyle(varRef: string): CSSProperties {
  return { '--accent': varRef } as CSSProperties;
}

export type ResultState =
  | { status: 'empty' }
  | { status: 'loading' }
  | { status: 'error'; message: string }
  | { status: 'success'; result: WeatherResultType; selection: LocationSelection };

export default function WeatherResult({ state }: { state: ResultState }) {
  if (state.status === 'empty') {
    return (
      <section className="panel">
        <div className="empty-state">
          <DropletIcon />
          <h4>No reading yet</h4>
          <p>
            Select a panchayat above and click <strong>Get Weather</strong> to fetch a downscaled prototype reading.
          </p>
        </div>
      </section>
    );
  }

  if (state.status === 'loading') {
    return (
      <section className="panel">
        <div className="panel-header">
          <div className="skeleton" style={{ height: 22, width: '60%' }} />
        </div>
        <p style={{ margin: '0 0 14px', fontSize: 13, color: 'var(--text-muted)' }}>Calculating Panchayat Weather…</p>
        <div className="reading-grid">
          {Array.from({ length: 4 }).map((_, i) => (
            <div className="skeleton" style={{ height: 104 }} key={i} />
          ))}
        </div>
      </section>
    );
  }

  if (state.status === 'error') {
    return (
      <section className="panel">
        <div className="empty-state">
          <AlertTriangleIcon />
          <h4>Could not fetch weather</h4>
          <p>{state.message}</p>
        </div>
      </section>
    );
  }

  const { result, selection } = state;

  return (
    <section className="panel">
      <div className="panel-header">
        <div className="panel-title">
          <div>
            <h3>{result.panchayat} Panchayat</h3>
            <p className="subtitle">
              {selection.district} District, {selection.state}
            </p>
          </div>
        </div>
        <div className="panel-tags">
          <span className="tag tag-method">{result.method}</span>
          <span className="tag tag-proto">{result.source}</span>
        </div>
      </div>

      <div className="reading-grid">
        <div className="reading-card" style={accentStyle('var(--data-temp)')}>
          <div className="icon-wrap">
            <ThermometerIcon />
          </div>
          <div className="reading-label">Temperature</div>
          <div className="reading-value">
            {result.temperature.toFixed(2)}
            <span className="reading-unit">°C</span>
          </div>
          <div className="reading-note">IDW-estimated</div>
        </div>
        <div className="reading-card" style={accentStyle('var(--data-rain)')}>
          <div className="icon-wrap">
            <RainIcon />
          </div>
          <div className="reading-label">Rainfall</div>
          <div className="reading-value">
            {result.rainfall.toFixed(2)}
            <span className="reading-unit">mm</span>
          </div>
          <div className="reading-note">Last 24 hours (synthetic)</div>
        </div>
        <div className="reading-card" style={accentStyle('var(--data-humidity)')}>
          <div className="icon-wrap">
            <DropletIcon />
          </div>
          <div className="reading-label">Humidity</div>
          <div className="reading-value">
            {result.humidity.toFixed(2)}
            <span className="reading-unit">%</span>
          </div>
          <div className="reading-note">IDW-estimated</div>
        </div>
        <div className="reading-card" style={accentStyle('var(--data-wind)')}>
          <div className="icon-wrap">
            <WindIcon />
          </div>
          <div className="reading-label">Wind Speed</div>
          <div className="reading-value">
            {result.wind_speed.toFixed(2)}
            <span className="reading-unit">km/h</span>
          </div>
          <div className="reading-note">IDW-estimated</div>
        </div>
      </div>

      <div className="info-notice">
        <InfoIcon />
        <span>
          This is a prototype result calculated using Inverse Distance Weighting (IDW) based on synthetic weather
          station data. It does not reflect live IMD observations.
        </span>
      </div>
    </section>
  );
}
