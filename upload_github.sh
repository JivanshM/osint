#!/bin/bash
# ─────────────────────────────────────────────────────────────
# OSINT Agent — GitHub Upload Helper
# ─────────────────────────────────────────────────────────────
# This script initializes a local git repository (if needed),
# prompts for a GitHub repository URL, and pushes the code.
# ─────────────────────────────────────────────────────────────

set -e

echo "[*] OSINT Agent GitHub Upload Helper"

# Ensure we're in the project root
if [ ! -f "pyproject.toml" ]; then
    echo "[-] Please run this script from the project root directory (e:\osint_agent or /opt/osint-agent)."
    exit 1
fi

# Check for git
if ! command -v git &> /dev/null; then
    echo "[-] Git is not installed. Please install git first."
    exit 1
fi

# Initialize git if not already present
if [ ! -d ".git" ]; then
    echo "[*] Initializing empty Git repository..."
    git init
    git branch -M main
else
    echo "[*] Existing Git repository detected."
fi

# Ensure .gitignore exists to prevent uploading node_modules & venvs
if [ ! -f ".gitignore" ]; then
    echo "[*] Creating default .gitignore..."
    cat > .gitignore << 'EOF'
.env
__pycache__/
*.pyc
.venv/
venv/
dist/
*.egg-info/
.pytest_cache/
reports/
frontend/node_modules/
frontend/dist/
.DS_Store
EOF
fi

# Status check
git status -s

read -p "[?] Do you want to stage and commit all changes? (Y/n): " confirm
confirm=${confirm:-Y}
if [[ "$confirm" =~ ^[Yy]$ ]]; then
    git add .
    git commit -m "feat: Kali Linux adaptation and native project setup" || echo "[!] Nothing to commit."
fi

echo ""
read -p "[?] Enter your GitHub Repository URL (e.g., https://github.com/username/osint-agent.git): " repo_url

if [ -z "$repo_url" ]; then
    echo "[-] No URL provided. Aborting push."
    exit 1
fi

# Check if origin already exists
if git remote | grep -q "^origin$"; then
    echo "[*] Remote 'origin' already exists. Updating URL..."
    git remote set-url origin "$repo_url"
else
    echo "[*] Adding remote '$repo_url'..."
    git remote add origin "$repo_url"
fi

echo "[*] Pushing to GitHub (main branch)..."
git push -u origin main

echo "[+] Done! Code pushed to $repo_url"
