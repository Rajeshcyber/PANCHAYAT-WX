import { useState, useCallback } from 'react';
import Header from './components/Header';
import Sidebar from './components/Sidebar';
import LocationSelector from './components/LocationSelector';
import WeatherResult, { type ResultState } from './components/WeatherResult';
import MapPanel from './components/MapPanel';
import HowItWorks from './components/HowItWorks';
import PrototypeNotice from './components/PrototypeNotice';
import DemoFallbackBanner from './components/DemoFallbackBanner';
import Toast from './components/Toast';
import { getPanchayatWeather, WeatherServiceError, type WeatherServiceErrorCause } from './services/weatherService';
import { getCoordinates, DEFAULT_SELECTION } from './data/locations';
import type { LocationSelection, WeatherResult as WeatherResultType } from './types';

const ERROR_MESSAGES: Record<WeatherServiceErrorCause, string | null> = {
  network:
    'Unable to connect to PANCHAYAT-WX backend. Please make sure the FastAPI server is running.',
  http: null, // use the backend-provided detail message as-is
  'invalid-response': 'The backend responded, but not in the format this dashboard expects.',
  unknown: 'Something went wrong while fetching the prototype weather reading.',
};

// Demo-only offline fallback, used strictly when the backend cannot be
// reached at all (a network-level failure), so the Phase 2 demo can
// still show the dashboard end-to-end. Always shown with an explicit
// "Demo Fallback" banner — never presented as a live/IMD reading.
function buildDemoFallback(selection: LocationSelection, latitude: number, longitude: number): WeatherResultType {
  return {
    panchayat: selection.panchayat,
    latitude,
    longitude,
    temperature: 32.37,
    rainfall: 15.46,
    humidity: 74.54,
    wind_speed: 18.66,
    method: 'IDW',
    source: 'demo-fallback-offline',
  };
}

export default function App() {
  const [selection, setSelection] = useState<LocationSelection>(DEFAULT_SELECTION);
  const [resultState, setResultState] = useState<ResultState>({ status: 'empty' });
  const [mapLocation, setMapLocation] = useState<(LocationSelection & { latitude: number; longitude: number }) | null>(
    null
  );
  const [toastMessage, setToastMessage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [usedFallback, setUsedFallback] = useState(false);

  const handleGetWeather = useCallback(async () => {
    const coords = getCoordinates(selection.state, selection.district, selection.mandal, selection.panchayat);

    if (!coords) {
      setResultState({ status: 'error', message: 'No prototype coordinates are available for this location yet.' });
      return;
    }

    setIsLoading(true);
    setUsedFallback(false);
    setResultState({ status: 'loading' });

    try {
      const result = await getPanchayatWeather({
        panchayat: selection.panchayat,
        mandal: selection.mandal,
        district: selection.district,
        state: selection.state,
        latitude: coords.latitude,
        longitude: coords.longitude,
      });

      setResultState({ status: 'success', result, selection });
      setMapLocation({ ...selection, latitude: result.latitude, longitude: result.longitude });
    } catch (err) {
      if (err instanceof WeatherServiceError && err.cause === 'network') {
        // Backend truly unreachable — fall back to clearly-labeled demo data.
        const fallback = buildDemoFallback(selection, coords.latitude, coords.longitude);
        setUsedFallback(true);
        setResultState({ status: 'success', result: fallback, selection });
        setMapLocation({ ...selection, latitude: fallback.latitude, longitude: fallback.longitude });
        setToastMessage('Backend unreachable — showing demo fallback data.');
      } else {
        const message =
          err instanceof WeatherServiceError ? ERROR_MESSAGES[err.cause] || err.message : ERROR_MESSAGES.unknown;
        setResultState({ status: 'error', message: message ?? ERROR_MESSAGES.unknown! });
        setToastMessage(message);
      }
    } finally {
      setIsLoading(false);
    }
  }, [selection]);

  return (
    <>
      <Header />
      <Sidebar />
      <main className="app-main">
        <div className="page-heading">
          <h2>Panchayat Weather Dashboard</h2>
          <p>Select your location to get panchayat-level weather intelligence</p>
        </div>

        {usedFallback && <DemoFallbackBanner />}

        <LocationSelector
          selection={selection}
          onChange={setSelection}
          onGetWeather={handleGetWeather}
          isLoading={isLoading}
        />

        <div className="results-grid">
          <WeatherResult state={resultState} />
          <MapPanel location={mapLocation} />
        </div>

        <HowItWorks />
        <PrototypeNotice />

        <div className="app-footer-note">
          <span>PANCHAYAT-WX is a prototype system. Weather values shown are synthetic and for demonstration purposes only.</span>
          <span>Downscaling method: Inverse Distance Weighting (IDW)</span>
        </div>
      </main>
      <Toast message={toastMessage} onDismiss={() => setToastMessage(null)} />
    </>
  );
}
