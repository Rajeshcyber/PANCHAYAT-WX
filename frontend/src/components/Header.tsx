import { useEffect, useState } from 'react';
import { LeafIcon, AlertTriangleIcon, ClockIcon } from './Icons';
import { DATA_MODE } from '../config';

function formatClock(date: Date): string {
  return date.toLocaleString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export default function Header() {
  const [now, setNow] = useState(() => formatClock(new Date()));

  useEffect(() => {
    const id = setInterval(() => setNow(formatClock(new Date())), 30_000);
    return () => clearInterval(id);
  }, []);

  return (
    <header className="app-header">
      <div className="brand">
        <span className="brand-mark" style={{ color: '#7fd19d' }}>
          <LeafIcon />
        </span>
        <div className="brand-text">
          <h1>PANCHAYAT-WX</h1>
          <p>Panchayat-level Weather Intelligence</p>
        </div>
      </div>
      <div className="header-right">
        <span className="badge badge-solid">Prototype</span>
        <span className="badge badge-outline">{DATA_MODE.method}</span>
        <span className="badge badge-hatch">
          <AlertTriangleIcon /> Synthetic Data
        </span>
        <span className="header-clock">
          <ClockIcon />
          <span>{now}</span>
        </span>
      </div>
    </header>
  );
}
