import { Link, useLocation } from 'react-router-dom';
import { Search, LayoutDashboard, Cpu, Activity, Crosshair } from 'lucide-react';
import './Navbar.css';

export default function Navbar() {
  const { pathname } = useLocation();

  const links = [
    { to: '/', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/investigate', label: 'Investigate', icon: Search },
    { to: '/ctf', label: 'CTF Attack', icon: Crosshair },
    { to: '/modules', label: 'Modules', icon: Cpu },
  ];

  return (
    <nav className="navbar">
      <div className="navbar-inner container">
        <Link to="/" className="navbar-brand">
          <div className="brand-icon">
            <Activity size={22} />
          </div>
          <span className="brand-text">OSINT<span className="brand-accent">Agent</span></span>
        </Link>

        <div className="navbar-links">
          {links.map(({ to, label, icon: Icon }) => (
            <Link
              key={to}
              to={to}
              className={`nav-link ${pathname === to ? 'active' : ''}`}
            >
              <Icon size={16} />
              <span>{label}</span>
            </Link>
          ))}
        </div>

        <div className="navbar-status">
          <div className="status-dot" />
          <span className="status-text">Online</span>
        </div>
      </div>
    </nav>
  );
}
