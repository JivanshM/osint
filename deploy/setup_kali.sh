#!/bin/bash
# ─────────────────────────────────────────────────────────────
# OSINT Agent — Kali Linux Native Setup Script
# ─────────────────────────────────────────────────────────────
# This script installs the required dependencies to run the
# OSINT Agent directly on Kali Linux without Docker.
# ─────────────────────────────────────────────────────────────

set -e

echo "[*] Setting up OSINT Agent for Kali Linux..."

# Check if running as root or with sudo
if [ "$EUID" -ne 0 ]; then
  echo "[-] Please run as root (use sudo ./setup_kali.sh)"
  exit 1
fi

echo "[*] Updating package lists..."
apt-get update -y

echo "[*] Installing native Kali Linux OSINT and CTF tools..."
apt-get install -y --no-install-recommends \
    # Networking & Domain
    nmap \
    whois \
    dnsutils \
    net-tools \
    curl \
    wget \
    # Web enumeration & bruteforce
    gobuster \
    nikto \
    hydra \
    # Wordlists
    seclists \
    # File tools
    libimage-exiftool-perl \
    git \
    build-essential \
    libffi-dev

echo "[*] Installing ProjectDiscovery and OWASP tools..."
# In Kali, many go-based tools are already packaged nicely
apt-get install -y \
    subfinder \
    amass \
    httpx-toolkit # (Kali's package for ProjectDiscovery httpx)

echo "[*] Setting up Python virtual environment..."
# Kali's Python is usually externally managed, so a venv is required
apt-get install -y python3-venv python3-pip

# Create venv if it doesn't exist
if [ ! -d "/opt/osint-agent/venv" ]; then
    if [ -d "../venv" ]; then
        echo "[*] Virtual environment found."
    else
        echo "[*] Creating new virtual environment locally..."
        python3 -m venv .venv
    fi
fi

# Activate venv for installation
echo "[*] Installing Python dependencies..."
source .venv/bin/activate
pip install --upgrade pip
pip install -e .

# Extra deps sometimes not caught
pip install \
    langgraph langchain langchain-openai openai \
    trafilatura httpx sherlock-project \
    fastapi "uvicorn[standard]" rich typer \
    pydantic pydantic-settings python-dotenv \
    presidio-analyzer presidio-anonymizer \
    tenacity structlog \
    python-whois ipwhois dnspython \
    paramiko # For SSH bruteforce in CTF module

echo ""
echo "[+] Setup Complete!"
echo "─────────────────────────────────────────────────────────────"
echo "To run the agent locally:"
echo "1. source .venv/bin/activate"
echo "2. cp .env.example .env (and add your LLM API Key)"
echo "3. python cli.py investigate \"Your Target\""
echo "─────────────────────────────────────────────────────────────"
