import React, { useState, useEffect, useRef } from 'react';
import { Crosshair, Skull, RotateCcw, Target, Terminal, Shield, Flag, Key, Eye, AlertTriangle } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import { api } from '../api';
import './CTFAttack.css';

const PIPELINE_STAGES = [
  { id: 'connect', label: 'SSH Connect', icon: Key },
  { id: 'think',   label: 'Think',       icon: Eye },
  { id: 'execute', label: 'Execute',     icon: Terminal },
  { id: 'check',   label: 'Check',       icon: Shield },
  { id: 'report',  label: 'Report',      icon: Flag },
];

function CTFAttack() {
  const [target, setTarget] = useState('');
  const [sshUser, setSshUser] = useState('');
  const [sshPass, setSshPass] = useState('');
  const [sshPort, setSshPort] = useState('');
  const [status, setStatus] = useState('idle');
  const [attackId, setAttackId] = useState(null);
  const [attackData, setAttackData] = useState(null);
  const [error, setError] = useState(null);
  const termRef = useRef(null);

  // Auto-scroll terminal
  useEffect(() => {
    if (termRef.current) {
      termRef.current.scrollTop = termRef.current.scrollHeight;
    }
  }, [attackData]);

  const handleLaunch = async () => {
    if (!target.trim()) return;
    setStatus('launching');
    setError(null);
    setAttackData(null);

    try {
      const data = await api.startCTFAttack(target, {
        ssh_user: sshUser,
        ssh_pass: sshPass,
        ssh_port: sshPort ? parseInt(sshPort) : 0,
      });
      setAttackId(data.attack_id);
      setStatus('running');
      pollAttack(data.attack_id);
    } catch (e) {
      setStatus('error');
      setError(e.message || 'Failed to launch attack');
    }
  };

  const pollAttack = (id) => {
    const interval = setInterval(async () => {
      try {
        const data = await api.getCTFAttack(id);
        setAttackData(data);
        if (data.status === 'complete' || data.status === 'failed') {
          clearInterval(interval);
          setStatus(data.status === 'complete' ? 'done' : 'error');
          if (data.status === 'failed' && data.errors?.length) {
            setError(data.errors.join('; '));
          }
        }
      } catch (e) {
        clearInterval(interval);
        setStatus('error');
        setError(e.message);
      }
    }, 2000);
  };

  const handleReset = () => {
    setStatus('idle');
    setAttackId(null);
    setAttackData(null);
    setError(null);
  };

  const currentPhase = attackData?.phase || (status === 'running' ? 'connect' : '');
  const commandHistory = attackData?.command_history || [];
  const flags = attackData?.flags_found || [];
  const reasoning = attackData?.llm_reasoning || [];

  return (
    <div className="ctf-page">
      <div className="ctf-container">

        {/* ── Header ─────────────────────── */}
        <header className="ctf-header glass-card animate-fade">
          <div className="ctf-title-row">
            <Crosshair size={32} className="ctf-icon" />
            <div>
              <h1>CTF Attack Agent</h1>
              <p className="ctf-subtitle">Fully Autonomous • Scans, Discovers Credentials, Exploits • Just Give It a Target</p>
            </div>
          </div>
        </header>

        {/* ── Target + SSH Credentials ────── */}
        <section className="ctf-input glass-card animate-fade">
          <div className="panel-header">
            <Target size={20} color="var(--accent-red)" />
            <h2>Target & Credentials</h2>
          </div>

          <div className="target-input-row">
            <input
              type="text"
              className="input target-field"
              placeholder="IP or hostname — e.g. 10.10.10.1, hack.thm, or 'local vm port 2222'"
              value={target}
              onChange={(e) => setTarget(e.target.value)}
              disabled={status !== 'idle'}
              onKeyDown={(e) => e.key === 'Enter' && handleLaunch()}
            />
            {status === 'idle' ? (
              <button className="btn btn-danger btn-lg" onClick={handleLaunch} disabled={!target.trim()}>
                <Skull size={18} /> Launch Attack
              </button>
            ) : (
              <button className="btn btn-secondary" onClick={handleReset}>
                <RotateCcw size={16} /> Reset
              </button>
            )}
          </div>

          {/* SSH Credential fields */}
          {status === 'idle' && (
            <div className="ssh-creds-row">
              <input
                type="text"
                className="input ssh-field"
                placeholder="SSH User (optional hint)"
                value={sshUser}
                onChange={(e) => setSshUser(e.target.value)}
              />
              <input
                type="password"
                className="input ssh-field"
                placeholder="SSH Password (optional hint)"
                value={sshPass}
                onChange={(e) => setSshPass(e.target.value)}
              />
              <input
                type="text"
                className="input ssh-field ssh-port-field"
                placeholder="Port (22)"
                value={sshPort}
                onChange={(e) => setSshPort(e.target.value)}
              />
            </div>
          )}

          {status === 'idle' && (
            <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', marginTop: '8px' }}>
              💡 Just enter the target IP. The agent will scan, discover credentials, gain SSH access, and find flags autonomously. Creds above are optional hints.
            </p>
          )}
        </section>

        {/* ── Pipeline Stages ────────────── */}
        {status !== 'idle' && (
          <section className="ctf-pipeline glass-card animate-fade">
            <div className="pipeline-stages">
              {PIPELINE_STAGES.map((stage) => {
                const Icon = stage.icon;
                const isActive = currentPhase === stage.id;
                const isDone = stage.id === 'connect' && status !== 'launching' && currentPhase !== 'connect';
                const isThinkDone = stage.id === 'think' && ['execute', 'check', 'report', 'done'].includes(currentPhase);
                const isExecDone = stage.id === 'execute' && ['check', 'report', 'done'].includes(currentPhase);
                const isCheckDone = stage.id === 'check' && ['report', 'done'].includes(currentPhase);
                const isReportDone = stage.id === 'report' && status === 'done';
                const completed = isDone || isThinkDone || isExecDone || isCheckDone || isReportDone;

                return (
                  <div key={stage.id}
                    className={`stage ${isActive ? 'active' : ''} ${completed ? 'done' : ''}`}>
                    <Icon size={18} />
                    <span>{stage.label}</span>
                    {attackData?.iteration > 0 && stage.id === 'think' && (
                      <span className="iteration-badge">#{attackData.iteration}</span>
                    )}
                  </div>
                );
              })}
            </div>
          </section>
        )}

        {/* ── Error Display ───────────────── */}
        {error && (
          <div className="ctf-error glass-card animate-fade">
            <AlertTriangle size={18} /> {error}
          </div>
        )}

        {/* ── Main Content: Terminal + Findings ── */}
        {(status === 'running' || status === 'done' || status === 'error') && (
          <div className="ctf-main-grid">

            {/* Terminal */}
            <section className="ctf-terminal glass-card">
              <div className="panel-header">
                <Terminal size={18} color="var(--accent-green)" />
                <span>SSH Terminal</span>
                <span className="terminal-info">
                  {commandHistory.length} commands • iteration {attackData?.iteration || 0}/{30}
                </span>
              </div>
              <div className="terminal-output" ref={termRef}>
                {commandHistory.length === 0 && status === 'running' && (
                  <div className="terminal-line dim">Connecting via SSH...</div>
                )}
                {commandHistory.map((entry, i) => {
                  const reasoning_entry = reasoning[i];
                  return (
                    <div key={i} className="terminal-block">
                      {reasoning_entry?.reasoning && (
                        <div className="terminal-line reasoning">
                          💡 {reasoning_entry.reasoning}
                        </div>
                      )}
                      <div className="terminal-line command">
                        <span className="prompt">$</span> {entry.command}
                      </div>
                      {entry.stdout && (
                        <div className="terminal-line output">{entry.stdout}</div>
                      )}
                      {entry.stderr && (
                        <div className="terminal-line stderr">{entry.stderr}</div>
                      )}
                      {entry.exit_code !== 0 && (
                        <div className="terminal-line exit-code">exit code: {entry.exit_code}</div>
                      )}
                    </div>
                  );
                })}
              </div>
            </section>

            {/* Findings sidebar */}
            <aside className="ctf-findings">
              {/* Flags */}
              <div className="finding-card glass-card">
                <div className="panel-header">
                  <Flag size={16} color="#f59e0b" />
                  <span>Flags</span>
                </div>
                <div className="finding-list">
                  {flags.length === 0 ? (
                    <div className="finding-empty">No flags captured yet</div>
                  ) : (
                    flags.map((f, i) => (
                      <div key={i} className="finding-item flag-item">🚩 {f}</div>
                    ))
                  )}
                </div>
              </div>

              {/* LLM Reasoning */}
              <div className="finding-card glass-card">
                <div className="panel-header">
                  <Eye size={16} color="#8b5cf6" />
                  <span>LLM Reasoning</span>
                </div>
                <div className="finding-list">
                  {reasoning.length === 0 ? (
                    <div className="finding-empty">Waiting for LLM decisions...</div>
                  ) : (
                    reasoning.slice(-5).map((r, i) => (
                      <div key={i} className="finding-item reasoning-item">
                        <span className="reasoning-text">{r.reasoning || 'Analyzing...'}</span>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </aside>
          </div>
        )}

        {/* ── Final Report ───────────────── */}
        {status === 'done' && attackData?.report && (
          <section className="ctf-report glass-card animate-fade">
            <div className="panel-header">
              <Shield size={20} color="var(--accent-green)" />
              <h2>CTF Attack Report</h2>
            </div>
            <div className="report-content">
              <ReactMarkdown>{attackData.report}</ReactMarkdown>
            </div>
          </section>
        )}
      </div>
    </div>
  );
}

export default CTFAttack;
