import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Search, Shield, Cpu, Clock, ArrowRight, Zap, Globe, AlertTriangle } from 'lucide-react';
import { api } from '../api';
import './Dashboard.css';

export default function Dashboard() {
  const [health, setHealth] = useState(null);
  const [investigations, setInvestigations] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.health().catch(() => null),
      api.listInvestigations().catch(() => []),
    ]).then(([h, inv]) => {
      setHealth(h);
      setInvestigations(inv);
      setLoading(false);
    });
  }, []);

  const moduleCount = health ? Object.keys(health.available_modules).length : 0;
  const activeCount = health ? Object.values(health.available_modules).filter(Boolean).length : 0;

  return (
    <div className="page">
      <div className="container">
        {/* ── Hero ────────────────────────────────────── */}
        <section className="hero animate-fade">
          <div className="hero-badge">
            <Zap size={14} />
            <span>Autonomous Intelligence System</span>
          </div>
          <h1 className="hero-title">
            <span className="hero-line">Open-Source</span>
            <span className="hero-line gradient-text">Intelligence Agent</span>
          </h1>
          <p className="hero-subtitle">
            AI-powered OSINT engine with 25+ modules — port scanning, DNS recon,
            subdomain enumeration, identity resolution, and deep web analysis.
            All automated, all open-source.
          </p>
          <div className="hero-actions">
            <Link to="/investigate" className="btn btn-primary btn-lg">
              <Search size={18} />
              Launch Investigation
            </Link>
            <Link to="/modules" className="btn btn-secondary btn-lg">
              <Cpu size={18} />
              View Modules
            </Link>
          </div>
        </section>

        {/* ── Stats ───────────────────────────────────── */}
        <section className="stats-grid stagger">
          <div className="stat-card glass-card glow animate-fade">
            <div className="stat-icon" style={{ background: 'var(--accent-cyan-dim)' }}>
              <Shield size={22} color="var(--accent-cyan)" />
            </div>
            <div className="stat-info">
              <span className="stat-value">{loading ? '...' : `${activeCount}/${moduleCount}`}</span>
              <span className="stat-label">Active Modules</span>
            </div>
          </div>
          <div className="stat-card glass-card glow animate-fade">
            <div className="stat-icon" style={{ background: 'var(--accent-green-dim)' }}>
              <Globe size={22} color="var(--accent-green)" />
            </div>
            <div className="stat-info">
              <span className="stat-value">{health?.status === 'operational' ? '✓' : '✗'}</span>
              <span className="stat-label">Server Status</span>
            </div>
          </div>
          <div className="stat-card glass-card glow animate-fade">
            <div className="stat-icon" style={{ background: 'var(--accent-purple-dim)' }}>
              <Search size={22} color="var(--accent-purple)" />
            </div>
            <div className="stat-info">
              <span className="stat-value">{investigations.length}</span>
              <span className="stat-label">Investigations</span>
            </div>
          </div>
          <div className="stat-card glass-card glow animate-fade">
            <div className="stat-icon" style={{ background: 'var(--accent-yellow-dim)' }}>
              <Zap size={22} color="var(--accent-yellow)" />
            </div>
            <div className="stat-info">
              <span className="stat-value">8</span>
              <span className="stat-label">OS Tools</span>
            </div>
          </div>
        </section>

        {/* ── Tool Categories ─────────────────────────── */}
        <section className="tools-section animate-slide">
          <h2 className="section-title">Intelligence Domains</h2>
          <div className="tools-grid stagger">
            {[
              { name: 'Search', desc: 'SearXNG, Jina, Trafilatura', icon: '🔍', color: 'var(--accent-cyan)' },
              { name: 'Identity', desc: 'Sherlock, EmailRep, HaveIBeenPwned', icon: '👤', color: 'var(--accent-green)' },
              { name: 'Cyber', desc: 'Nmap, InternetDB, CRT.SH, URLhaus', icon: '🛡️', color: 'var(--accent-red)' },
              { name: 'DNS & Recon', desc: 'dig, WHOIS, Amass, Subfinder', icon: '🌐', color: 'var(--accent-purple)' },
              { name: 'Network', desc: 'OpenCorporates, Blockchain, Blockchair', icon: '🔗', color: 'var(--accent-orange)' },
              { name: 'Geolocation', desc: 'SunCalc, Open-Meteo, Nominatim', icon: '📍', color: 'var(--accent-yellow)' },
              { name: 'Harvesting', desc: 'theHarvester, httpx, ExifTool', icon: '🕷️', color: '#ff6b9d' },
              { name: 'Predictive', desc: 'GDELT news monitoring (60K+ sources)', icon: '📊', color: '#4ecdc4' },
            ].map((tool) => (
              <div key={tool.name} className="tool-card glass-card glow animate-fade">
                <span className="tool-emoji">{tool.icon}</span>
                <h3 className="tool-name" style={{ color: tool.color }}>{tool.name}</h3>
                <p className="tool-desc">{tool.desc}</p>
              </div>
            ))}
          </div>
        </section>

        {/* ── Recent Investigations ────────────────────── */}
        {investigations.length > 0 && (
          <section className="recent-section animate-slide">
            <h2 className="section-title">Recent Investigations</h2>
            <div className="recent-list">
              {investigations.slice(0, 5).map((inv) => (
                <Link
                  key={inv.id}
                  to={`/investigate?id=${inv.id}`}
                  className="recent-item glass-card"
                >
                  <div className="recent-info">
                    <span className="recent-mission">{inv.mission}</span>
                    <span className="recent-time">
                      <Clock size={12} /> {new Date(inv.started_at).toLocaleString()}
                    </span>
                  </div>
                  <div className="recent-right">
                    <span className={`badge badge-${inv.status === 'complete' ? 'success' : inv.status === 'failed' ? 'danger' : 'info'}`}>
                      {inv.status}
                    </span>
                    <ArrowRight size={16} className="recent-arrow" />
                  </div>
                </Link>
              ))}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
