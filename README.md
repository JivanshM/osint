# 🔍 OSINT God Agent

**Autonomous Multi-Agent Open-Source Intelligence System**

An AI-powered intelligence engine that accepts high-level investigation prompts and autonomously plans, gathers data from 20+ OSINT APIs + 8 open-source Linux tools, cross-verifies findings, and synthesizes comprehensive intelligence reports.

## Architecture

```
Mission Prompt → Guardrails → Orchestrator (LangGraph)
                                    ├── Plan (LLM decomposes mission)
                                    ├── Gather (agents call APIs + OS tools in parallel)
                                    ├── Verify (cross-reference findings)
                                    └── Synthesize (generate report)
```

### 8 Intelligence Domains

| Domain | Tools | Capability |
|--------|-------|------------|
| **Search** | SearXNG, Jina.ai, Trafilatura | Meta-search, web scraping, content extraction |
| **Identity** | Sherlock, EmailRep, PwnedPasswords | Username lookup, email rep, breach checks |
| **Geolocation** | SunCalc, Open-Meteo, Nominatim | Shadow chronolocation, weather, geocoding |
| **Predictive** | GDELT | Global news monitoring (60K+ sources) |
| **Cyber** | InternetDB, CRT.SH, URLhaus | IP recon, certificate transparency, malware URLs |
| **Network** | OpenCorporates, Blockchain, Blockchair | Corporate registries, blockchain analysis |
| **Dark Web** | PwnedPasswords | Breach intelligence |
| **OS Tools** | Nmap, WHOIS, dig, theHarvester, ExifTool, Amass, Subfinder, httpx | Port scanning, DNS enum, subdomain discovery, metadata extraction |

## Quick Start (Local)

```bash
# 1. Clone and install
pip install -e .

# 2. Configure
cp .env.example .env
# Edit .env — set LLM_API_KEY

# 3. Run an investigation
python cli.py investigate "Investigate OpenAI before I freelance for them"

# 4. Or start the API server
uvicorn api.server:app --reload
```

## 🐉 Native Kali Linux Setup (Recommended for Pentesters)

If you are running Kali Linux natively (or inside a Kali VM), you can configure the agent to use all packaged CLI tools directly without Docker, taking full advantage of the environment.

```bash
# 1. Clone the repo
git clone <your-repo-url>
cd osint-agent

# 2. Run the Kali setup script (as root/sudo)
# This installs all required APT packages (nmap, gobuster, httpx-toolkit, etc.)
# and sets up a Python virtual environment automatically.
sudo bash deploy/setup_kali.sh

# 3. Activate the environment and configure
source .venv/bin/activate
cp .env.example .env

# 4. Start hacking!
python cli.py investigate "Target Name"
```

## 🚀 Deploy to DigitalOcean (Recommended)

The Docker setup installs **all Linux OSINT tools** automatically — nmap, whois, dig, exiftool, theHarvester, amass, subfinder, httpx.

### Option 1: One-Command Deploy

```bash
# On a fresh Ubuntu 22.04+ droplet:
# 1. Clone the repo
git clone <your-repo-url> /opt/osint-agent && cd /opt/osint-agent

# 2. Run the bootstrap script
bash deploy/setup_server.sh
```

### Option 2: Docker Compose

```bash
# 1. Create .env with your LLM key
echo "LLM_API_KEY=your-openrouter-key" > .env

# 2. Build and run
docker compose up -d --build

# 3. Check health
curl http://localhost:8000/health

# 4. View logs
docker compose logs -f
```

### API Usage (from your Windows machine)

```bash
# Launch an investigation
curl -X POST http://YOUR_SERVER_IP:8000/investigate \
  -H "Content-Type: application/json" \
  -d '{"mission": "Investigate example.com — full recon"}'

# Check results
curl http://YOUR_SERVER_IP:8000/investigations/INVESTIGATION_ID
```

## CLI Commands

```bash
python cli.py investigate "Your mission prompt here"
python cli.py status    # Check system status
python cli.py validate "Your prompt"  # Test guardrails
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/investigate` | Launch investigation |
| GET | `/investigations/{id}` | Get report |
| GET | `/investigations` | List all |
| GET | `/health` | System status |
| GET | `/modules` | Module availability |

## Compliance

- **Guardrails**: Blocks exploitation, hacking, stalking requests
- **PII Redaction**: Microsoft Presidio strips sensitive data
- **Rate Limiting**: Per-API token buckets

## LLM Configuration

```env
LLM_API_KEY=your-key
LLM_BASE_URL=https://openrouter.ai/api/v1
LLM_MODEL=google/gemini-2.0-flash-001
```

