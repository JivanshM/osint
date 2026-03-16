const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export const api = {
  async health() {
    const res = await fetch(`${API_BASE}/health`);
    if (!res.ok) throw new Error('Health check failed');
    return res.json();
  },

  async modules() {
    const res = await fetch(`${API_BASE}/modules`);
    if (!res.ok) throw new Error('Failed to fetch modules');
    return res.json();
  },

  async startInvestigation(mission, maxIterations = 2) {
    const res = await fetch(`${API_BASE}/investigate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mission, max_iterations: maxIterations }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      let errMsg = 'Investigation failed to launch';
      if (Array.isArray(err.detail)) {
        // Handle FastAPI 422 validation errors
        errMsg = err.detail.map(e => `${e.loc[e.loc.length - 1]}: ${e.msg}`).join(', ');
      } else if (err.detail?.error) {
        errMsg = err.detail.error;
        if (err.detail.reason) errMsg += ` — ${err.detail.reason}`;
      } else if (err.detail) {
        errMsg = typeof err.detail === 'string' ? err.detail : JSON.stringify(err.detail);
      }
      throw new Error(errMsg);
    }
    return res.json();
  },

  async getInvestigation(id) {
    const res = await fetch(`${API_BASE}/investigations/${id}`);
    if (!res.ok) throw new Error('Investigation not found');
    return res.json();
  },

  async listInvestigations() {
    const res = await fetch(`${API_BASE}/investigations`);
    if (!res.ok) throw new Error('Failed to list investigations');
    return res.json();
  },

  // ── CTF Attack API ────────────────────────────
  async startCTFAttack(target, { ssh_user = '', ssh_pass = '', ssh_port = 0 } = {}) {
    const res = await fetch(`${API_BASE}/ctf/attack`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ target, ssh_user, ssh_pass, ssh_port }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'CTF attack failed to launch');
    }
    return res.json();
  },

  async getCTFAttack(id) {
    const res = await fetch(`${API_BASE}/ctf/attacks/${id}`);
    if (!res.ok) throw new Error('CTF attack not found');
    return res.json();
  },

  async listCTFAttacks() {
    const res = await fetch(`${API_BASE}/ctf/attacks`);
    if (!res.ok) throw new Error('Failed to list CTF attacks');
    return res.json();
  },
};
