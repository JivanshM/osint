import { useState, useEffect, useRef } from 'react';
import { useSearchParams } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Send, Loader2, FileText, AlertCircle, RotateCcw, Clock } from 'lucide-react';
import { api } from '../api';
import ScoreGauge from '../components/ScoreGauge';
import './Investigate.css';

export default function Investigate() {
  const [searchParams] = useSearchParams();
  const [mission, setMission] = useState('');
  const [status, setStatus] = useState('idle'); // idle | launching | polling | complete | error
  const [invId, setInvId] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const pollRef = useRef(null);

  // Load existing investigation from URL param
  useEffect(() => {
    const id = searchParams.get('id');
    if (id) {
      setInvId(id);
      setStatus('polling');
      pollInvestigation(id);
    }
  }, [searchParams]);

  const pollInvestigation = (id) => {
    const poll = async () => {
      try {
        const data = await api.getInvestigation(id);
        setResult(data);
        if (data.status === 'complete' || data.status === 'failed') {
          setStatus(data.status === 'complete' ? 'complete' : 'error');
          if (data.status === 'failed') setError(data.errors?.join(', ') || 'Investigation failed');
          clearInterval(pollRef.current);
        }
      } catch (e) {
        setError(e.message);
        setStatus('error');
        clearInterval(pollRef.current);
      }
    };
    poll();
    pollRef.current = setInterval(poll, 3000);
  };

  useEffect(() => {
    return () => { if (pollRef.current) clearInterval(pollRef.current); };
  }, []);

  const handleLaunch = async () => {
    if (!mission.trim()) return;
    setStatus('launching');
    setError('');
    setResult(null);

    try {
      const data = await api.startInvestigation(mission);
      setInvId(data.investigation_id);
      setStatus('polling');
      pollInvestigation(data.investigation_id);
    } catch (e) {
      setStatus('error');
      setError(e.message);
    }
  };

  const handleReset = () => {
    if (pollRef.current) clearInterval(pollRef.current);
    setMission('');
    setStatus('idle');
    setInvId(null);
    setResult(null);
    setError('');
  };

  const scores = result?.scores || {};
  const hasScores = scores && !scores.note && Object.keys(scores).length > 0;

  const prompts = [
    'Investigate example.com — full recon: subdomains, ports, tech stack',
    'Find all social media accounts for username "johndoe"',
    'What is the cyber risk profile of acme-corp.com?',
    'DNS enumeration and certificate transparency for target.org',
  ];

  return (
    <div className="page">
      <div className="container">
        <div className="investigate-layout">
          {/* ── Input Panel ─────────────────────────── */}
          <section className="input-panel glass-card animate-fade">
            <div className="panel-header">
              <FileText size={20} color="var(--accent-cyan)" />
              <h2>Investigation Mission</h2>
            </div>

            <textarea
              className="textarea mission-input"
              placeholder="Describe your OSINT investigation mission...&#10;&#10;Example: Investigate example.com — find subdomains, open ports, tech stack, email addresses, and corporate records."
              value={mission}
              onChange={(e) => setMission(e.target.value)}
              disabled={status !== 'idle'}
              rows={5}
            />

            {status === 'idle' && (
              <div className="prompt-suggestions">
                <span className="suggestions-label">Try:</span>
                {prompts.map((p, i) => (
                  <button
                    key={i}
                    className="suggestion-chip"
                    onClick={() => setMission(p)}
                  >
                    {p.slice(0, 60)}...
                  </button>
                ))}
              </div>
            )}

            <div className="input-actions">
              {status === 'idle' ? (
                <button
                  className="btn btn-primary btn-lg"
                  onClick={handleLaunch}
                  disabled={!mission.trim()}
                >
                  <Send size={18} />
                  Launch Investigation
                </button>
              ) : (
                <button className="btn btn-secondary" onClick={handleReset}>
                  <RotateCcw size={16} />
                  New Investigation
                </button>
              )}
            </div>
          </section>

          {/* ── Status / Results ─────────────────────── */}
          {status === 'launching' && (
            <div className="status-panel glass-card animate-fade">
              <Loader2 size={32} className="spin-icon" />
              <h3>Launching investigation...</h3>
              <p className="status-sub">Validating mission through compliance guardrails</p>
            </div>
          )}

          {status === 'polling' && (
            <div className="status-panel glass-card animate-fade">
              <div className="pipeline-status">
                <div className="pipeline-header">
                  <Loader2 size={24} className="spin-icon" />
                  <h3>Investigation in Progress</h3>
                </div>
                <p className="status-sub">
                  Pipeline: Plan → Gather → Verify → Synthesize
                </p>
                <div className="pipeline-bar">
                  <div className="pipeline-fill" />
                </div>
                <div className="pipeline-meta">
                  <span><Clock size={14} /> ID: <code>{invId}</code></span>
                  <span className="badge badge-info">
                    {result?.status || 'running'}
                  </span>
                </div>
              </div>
            </div>
          )}

          {status === 'error' && (
            <div className="status-panel error-panel glass-card animate-fade">
              <AlertCircle size={28} color="var(--accent-red)" />
              <h3>Investigation Error</h3>
              <p className="error-msg">{error}</p>
              <button className="btn btn-secondary" onClick={handleReset}>
                <RotateCcw size={16} />
                Try Again
              </button>
            </div>
          )}

          {status === 'complete' && result && (
            <div className="results-panel animate-slide">
              {/* Scores */}
              {hasScores && (
                <div className="scores-row glass-card">
                  <h3 className="scores-title">Intelligence Scores</h3>
                  <div className="scores-grid">
                    {Object.entries(scores).map(([key, value]) => (
                      <ScoreGauge
                        key={key}
                        score={typeof value === 'number' ? value : 0}
                        label={key.replace(/_/g, ' ')}
                        size={90}
                      />
                    ))}
                  </div>
                </div>
              )}

              {/* Report */}
              <div className="report-panel glass-card">
                <div className="report-header">
                  <FileText size={20} color="var(--accent-cyan)" />
                  <h3>Intelligence Report</h3>
                </div>
                <div className="report-content">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {result.report || '*No report generated.*'}
                  </ReactMarkdown>
                </div>
              </div>

              {/* Errors */}
              {result.errors?.length > 0 && (
                <div className="errors-panel glass-card">
                  <h4>
                    <AlertCircle size={16} color="var(--accent-yellow)" />
                    Warnings ({result.errors.length})
                  </h4>
                  <ul>
                    {result.errors.map((e, i) => <li key={i}>{e}</li>)}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
