import { useState, useEffect } from 'react';
import { CheckCircle2, XCircle, RefreshCw, Search, Cpu } from 'lucide-react';
import { api } from '../api';
import './Modules.css';

const MODULE_META = {
  search_searxng: { label: 'SearXNG', domain: 'Search', icon: '🔍', desc: 'Meta-search across 70+ engines' },
  search_jina: { label: 'Jina AI', domain: 'Search', icon: '📄', desc: 'Rapid single-page text extraction' },
  search_trafilatura: { label: 'Trafilatura', domain: 'Search', icon: '🕸️', desc: 'Deep web content extraction' },
  identity_sherlock: { label: 'Sherlock', domain: 'Identity', icon: '🕵️', desc: 'Username lookup across 400+ platforms' },
  identity_emailrep: { label: 'EmailRep', domain: 'Identity', icon: '📧', desc: 'Email reputation scoring' },
  identity_pwnedpasswords: { label: 'PwnedPasswords', domain: 'Identity', icon: '🔑', desc: 'Breach password check (k-anonymity)' },
  geolocation_suncalc: { label: 'SunCalc', domain: 'Geolocation', icon: '☀️', desc: 'Solar position for shadow analysis' },
  geolocation_open_meteo: { label: 'Open-Meteo', domain: 'Geolocation', icon: '🌤️', desc: 'Historical weather verification' },
  geolocation_nominatim: { label: 'Nominatim', domain: 'Geolocation', icon: '📍', desc: 'OpenStreetMap geocoding' },
  predictive_gdelt: { label: 'GDELT', domain: 'Predictive', icon: '📊', desc: 'Global news monitoring (60K+ sources)' },
  cyber_internetdb: { label: 'InternetDB', domain: 'Cyber', icon: '🛡️', desc: 'Free Shodan IP recon (ports, vulns)' },
  cyber_crtsh: { label: 'CRT.SH', domain: 'Cyber', icon: '🔐', desc: 'Certificate transparency log search' },
  cyber_urlhaus: { label: 'URLhaus', domain: 'Cyber', icon: '🚨', desc: 'Malicious URL database' },
  network_opencorporates: { label: 'OpenCorporates', domain: 'Network', icon: '🏢', desc: 'Corporate registry search (140+ jurisdictions)' },
  network_blockchain: { label: 'Blockchain', domain: 'Network', icon: '⛓️', desc: 'Bitcoin/Ethereum transaction lookup' },
  network_blockchair: { label: 'Blockchair', domain: 'Network', icon: '🔗', desc: 'Multi-chain blockchain explorer' },
  breach_pwnedpasswords: { label: 'Breach Check', domain: 'Breach', icon: '💀', desc: 'Password breach database' },
  ostools_nmap: { label: 'Nmap', domain: 'OS Tools', icon: '🔌', desc: 'Port scanning & service fingerprinting' },
  ostools_whois: { label: 'WHOIS', domain: 'OS Tools', icon: '📋', desc: 'Domain/IP registration lookup' },
  ostools_dns: { label: 'dig / DNS', domain: 'OS Tools', icon: '🌐', desc: 'DNS record enumeration (A, MX, TXT, NS...)' },
  ostools_harvester: { label: 'theHarvester', domain: 'OS Tools', icon: '🕷️', desc: 'Email & subdomain harvesting' },
  ostools_exiftool: { label: 'ExifTool', domain: 'OS Tools', icon: '📷', desc: 'Image/doc metadata extraction (GPS, EXIF)' },
  ostools_amass: { label: 'Amass', domain: 'OS Tools', icon: '🗺️', desc: 'OWASP subdomain enumeration (50+ sources)' },
  ostools_subfinder: { label: 'Subfinder', domain: 'OS Tools', icon: '🔎', desc: 'Fast passive subdomain discovery' },
  ostools_httpx: { label: 'httpx', domain: 'OS Tools', icon: '⚡', desc: 'HTTP probing, tech & CDN detection' },
};

export default function Modules() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('');

  const fetchModules = () => {
    setLoading(true);
    api.modules()
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  };

  useEffect(() => { fetchModules(); }, []);

  const modules = data?.modules || {};
  const entries = Object.entries(modules)
    .filter(([key]) => {
      if (!filter) return true;
      const meta = MODULE_META[key] || {};
      return (
        key.toLowerCase().includes(filter.toLowerCase()) ||
        meta.label?.toLowerCase().includes(filter.toLowerCase()) ||
        meta.domain?.toLowerCase().includes(filter.toLowerCase())
      );
    });

  // Group by domain
  const grouped = {};
  entries.forEach(([key, active]) => {
    const meta = MODULE_META[key] || { label: key, domain: 'Other', icon: '📦', desc: '' };
    if (!grouped[meta.domain]) grouped[meta.domain] = [];
    grouped[meta.domain].push({ key, active, ...meta });
  });

  const totalActive = data?.active || 0;
  const total = data?.total || 0;

  return (
    <div className="page">
      <div className="container">
        <div className="modules-header animate-fade">
          <div>
            <h1 className="page-title">
              <Cpu size={28} color="var(--accent-cyan)" />
              Modules
            </h1>
            <p className="page-subtitle">
              {totalActive}/{total} modules active — all free, no API keys required
            </p>
          </div>
          <div className="modules-actions">
            <div className="search-wrap">
              <Search size={16} />
              <input
                className="input search-input"
                placeholder="Filter modules..."
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
              />
            </div>
            <button className="btn btn-secondary btn-sm" onClick={fetchModules}>
              <RefreshCw size={14} />
              Refresh
            </button>
          </div>
        </div>

        {loading ? (
          <div className="modules-loading">
            <div className="spinner spinner-lg" />
            <p>Loading modules...</p>
          </div>
        ) : (
          <div className="modules-groups stagger">
            {Object.entries(grouped).map(([domain, mods]) => (
              <section key={domain} className="module-group animate-fade">
                <h2 className="group-title">{domain}</h2>
                <div className="module-grid">
                  {mods.map((mod) => (
                    <div
                      key={mod.key}
                      className={`module-card glass-card glow ${mod.active ? '' : 'inactive'}`}
                    >
                      <div className="module-top">
                        <span className="module-icon">{mod.icon}</span>
                        {mod.active ? (
                          <CheckCircle2 size={18} color="var(--accent-green)" />
                        ) : (
                          <XCircle size={18} color="var(--accent-red)" />
                        )}
                      </div>
                      <h3 className="module-name">{mod.label}</h3>
                      <p className="module-desc">{mod.desc}</p>
                      <span className={`badge ${mod.active ? 'badge-success' : 'badge-danger'}`}>
                        {mod.active ? 'Active' : 'Inactive'}
                      </span>
                    </div>
                  ))}
                </div>
              </section>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
