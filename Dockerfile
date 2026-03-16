# ─────────────────────────────────────────────────────────────
# OSINT Agent — Production Dockerfile
# Ubuntu 22.04 + Python 3.11 + All Linux OSINT Tools
# ─────────────────────────────────────────────────────────────
FROM python:3.11-slim-bookworm AS base

LABEL maintainer="OSINT Agent"
LABEL description="Autonomous Multi-Agent OSINT System with Linux Tools"

# Prevent interactive prompts during install
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# ─── System OSINT Tools ──────────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Core networking tools
    nmap \
    whois \
    dnsutils \
    net-tools \
    curl \
    wget \
    # ExifTool for metadata extraction
    libimage-exiftool-perl \
    # Build tools (needed for some Python packages)
    build-essential \
    libffi-dev \
    # Git (needed for theHarvester and other tools)
    git \
    # Clean up
    && rm -rf /var/lib/apt/lists/*

# ─── Go-based OSINT tools (ProjectDiscovery + OWASP Amass) ──
# Install Go
ENV GO_VERSION=1.22.1
RUN curl -fsSL "https://go.dev/dl/go${GO_VERSION}.linux-amd64.tar.gz" | tar -C /usr/local -xzf - \
    && ln -s /usr/local/go/bin/go /usr/local/bin/go

# Install Subfinder
RUN go install -v github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest \
    && cp /root/go/bin/subfinder /usr/local/bin/

# Install httpx (ProjectDiscovery scanner, NOT the Python library)
RUN go install -v github.com/projectdiscovery/httpx/cmd/httpx@latest \
    && cp /root/go/bin/httpx /usr/local/bin/httpx-pd

# Install Amass
RUN go install -v github.com/owasp-amass/amass/v4/...@master \
    && cp /root/go/bin/amass /usr/local/bin/ 2>/dev/null || true

# Clean up Go build cache
RUN rm -rf /root/go/pkg /root/go/src /root/.cache/go-build \
    && rm -rf /usr/local/go

# ─── Python Application ─────────────────────────────────────
WORKDIR /app

# Install Python deps first (better Docker layer caching)
COPY pyproject.toml ./
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir . 2>/dev/null; \
    # Install deps manually if pyproject fails
    pip install --no-cache-dir \
        langgraph langchain langchain-openai openai \
        trafilatura httpx sherlock-project \
        fastapi "uvicorn[standard]" rich typer \
        pydantic pydantic-settings python-dotenv \
        presidio-analyzer presidio-anonymizer \
        tenacity structlog \
        python-whois ipwhois dnspython \
        theHarvester 2>/dev/null || true

# Copy application code
COPY . .

# ─── Rename httpx-pd to avoid conflict with Python httpx ────
# The ProjectDiscovery httpx binary was installed as httpx-pd above
# Update the wrapper to look for httpx-pd first, then httpx
RUN sed -i 's/"httpx"/"httpx-pd"/g' modules/ostools/httpx_scanner.py 2>/dev/null || true

# ─── Health check ────────────────────────────────────────────
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# ─── Expose API port ────────────────────────────────────────
EXPOSE 8000

# ─── Start the API server ───────────────────────────────────
CMD ["uvicorn", "api.server:app", "--host", "0.0.0.0", "--port", "8000"]
