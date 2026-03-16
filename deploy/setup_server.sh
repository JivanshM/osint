#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
# OSINT Agent — DigitalOcean Droplet Bootstrap Script
# 
# Run this on a fresh Ubuntu 22.04+ droplet:
#   curl -fsSL https://raw.githubusercontent.com/<your-repo>/main/deploy/setup_server.sh | bash
#   or: bash deploy/setup_server.sh
#
# What this script does:
#   1. Installs Docker & Docker Compose
#   2. Clones the repo (or uses local copy)
#   3. Prompts for LLM API key
#   4. Builds and starts the container
#   5. Sets up firewall (UFW)
# ─────────────────────────────────────────────────────────────
set -euo pipefail

echo "╔══════════════════════════════════════════════════╗"
echo "║  🔍 OSINT Agent — Server Setup                  ║"
echo "║  DigitalOcean Ubuntu Deployment                  ║"
echo "╚══════════════════════════════════════════════════╝"
echo ""

# ─── 1. Update system ───────────────────────────────────────
echo "📦 Updating system packages..."
apt-get update -qq && apt-get upgrade -y -qq

# ─── 2. Install Docker ──────────────────────────────────────
if ! command -v docker &>/dev/null; then
    echo "🐳 Installing Docker..."
    curl -fsSL https://get.docker.com | sh
    systemctl enable docker
    systemctl start docker
    echo "✅ Docker installed"
else
    echo "✅ Docker already installed"
fi

# Install Docker Compose plugin if not present
if ! docker compose version &>/dev/null; then
    echo "📦 Installing Docker Compose plugin..."
    apt-get install -y -qq docker-compose-plugin
fi

# ─── 3. Set up project directory ────────────────────────────
PROJECT_DIR="/opt/osint-agent"

if [ -d "$PROJECT_DIR" ]; then
    echo "📁 Project directory exists at $PROJECT_DIR"
    cd "$PROJECT_DIR"
else
    # If this script is run from the repo itself
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    REPO_DIR="$(dirname "$SCRIPT_DIR")"
    
    if [ -f "$REPO_DIR/pyproject.toml" ]; then
        echo "📁 Copying project to $PROJECT_DIR..."
        cp -r "$REPO_DIR" "$PROJECT_DIR"
        cd "$PROJECT_DIR"
    else
        echo "❌ Project files not found. Please clone the repo first:"
        echo "   git clone <your-repo-url> $PROJECT_DIR"
        exit 1
    fi
fi

# ─── 4. Configure environment ───────────────────────────────
if [ ! -f .env ]; then
    echo ""
    echo "⚙️  Setting up environment..."
    
    if [ -f .env.example ]; then
        cp .env.example .env
    else
        touch .env
    fi
    
    # Prompt for LLM API key
    echo ""
    read -rp "🔑 Enter your LLM API key (OpenRouter or AIML): " LLM_KEY
    if [ -n "$LLM_KEY" ]; then
        echo "LLM_API_KEY=$LLM_KEY" >> .env
        echo "✅ API key saved to .env"
    else
        echo "⚠️  No API key provided. Set LLM_API_KEY in .env before running."
    fi
else
    echo "✅ .env file exists"
fi

# ─── 5. Build and start ─────────────────────────────────────
echo ""
echo "🔨 Building Docker image (this may take 5-10 minutes on first run)..."
docker compose build --no-cache

echo ""
echo "🚀 Starting OSINT Agent..."
docker compose up -d

# ─── 6. Configure firewall ──────────────────────────────────
echo ""
echo "🔒 Configuring firewall..."
if command -v ufw &>/dev/null; then
    ufw allow 22/tcp    # SSH
    ufw allow 8000/tcp  # OSINT Agent API
    ufw --force enable
    echo "✅ Firewall configured (ports 22, 8000 open)"
fi

# ─── 7. Wait for health check ───────────────────────────────
echo ""
echo "⏳ Waiting for server to start..."
for i in {1..30}; do
    if curl -sf http://localhost:8000/health > /dev/null 2>&1; then
        echo "✅ Server is healthy!"
        break
    fi
    sleep 2
done

# ─── 8. Print summary ───────────────────────────────────────
SERVER_IP=$(curl -sf http://checkip.amazonaws.com 2>/dev/null || hostname -I | awk '{print $1}')

echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║  ✅ OSINT Agent Deployed Successfully!           ║"
echo "╠══════════════════════════════════════════════════╣"
echo "║                                                  ║"
echo "║  API URL:  http://$SERVER_IP:8000                ║"
echo "║  Health:   http://$SERVER_IP:8000/health         ║"
echo "║  Docs:     http://$SERVER_IP:8000/docs           ║"
echo "║                                                  ║"
echo "║  Commands:                                       ║"
echo "║    docker compose logs -f    # View logs         ║"
echo "║    docker compose restart    # Restart           ║"
echo "║    docker compose down       # Stop              ║"
echo "║                                                  ║"
echo "╚══════════════════════════════════════════════════╝"
echo ""
echo "🔍 Test it:"
echo "   curl http://$SERVER_IP:8000/health"
echo "   curl -X POST http://$SERVER_IP:8000/investigate -H 'Content-Type: application/json' -d '{\"mission\": \"Investigate example.com\"}'"
