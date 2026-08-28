import type { ReactNode } from 'react';
import { DashboardIcon, MapIcon, UsersIcon, CloudIcon, BellIcon, InfoIcon } from './Icons';

interface NavItem {
  label: string;
  icon: ReactNode;
  active?: boolean;
  comingSoon?: boolean;
}

const NAV_ITEMS: NavItem[] = [
  { label: 'Dashboard', icon: <DashboardIcon />, active: true },
  { label: 'Weather Map', icon: <MapIcon />, comingSoon: true },
  { label: 'Panchayats', icon: <UsersIcon />, comingSoon: true },
  { label: 'Forecast', icon: <CloudIcon />, comingSoon: true },
  { label: 'Alerts', icon: <BellIcon />, comingSoon: true },
  { label: 'About', icon: <InfoIcon />, comingSoon: true },
];

export default function Sidebar() {
  return (
    <nav className="app-sidebar" aria-label="Primary">
      {NAV_ITEMS.map((item) => (
        <div
          key={item.label}
          className={`nav-item ${item.active ? 'active' : ''} ${item.comingSoon ? 'disabled' : ''}`}
          role="button"
          aria-disabled={!!item.comingSoon}
          tabIndex={0}
        >
          {item.icon}
          <span>{item.label}</span>
          {item.comingSoon ? <span className="nav-soon">Soon</span> : null}
        </div>
      ))}
      <div className="sidebar-footer">
        <h3>About PANCHAYAT-WX</h3>
        <p>
          Bringing panchayat-level weather intelligence to agro-advisory planning across Andhra Pradesh, one
          downscaled reading at a time.
        </p>
      </div>
    </nav>
  );
}
