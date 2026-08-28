import { AlertTriangleIcon } from './Icons';

export default function DemoFallbackBanner() {
  return (
    <div className="demo-fallback-banner">
      <AlertTriangleIcon />
      <span>Demo Fallback — Synthetic Data (backend unreachable)</span>
    </div>
  );
}
