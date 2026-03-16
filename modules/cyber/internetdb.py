"""
Shodan InternetDB — Free IP Reconnaissance.
FREE — no API key needed. Returns open ports, hostnames, CPEs, vulns, and tags for any IP.
"""
from __future__ import annotations

import httpx
import structlog

logger = structlog.get_logger()

API_URL = "https://internetdb.shodan.io"


def lookup_ip(ip: str) -> dict:
    """
    Query Shodan InternetDB for open ports, vulnerabilities, and metadata.
    Completely free, no API key or account needed.

    Args:
        ip: IPv4 address to look up
    """
    logger.info("InternetDB lookup", ip=ip)

    with httpx.Client(timeout=15.0) as client:
        resp = client.get(f"{API_URL}/{ip}")

        if resp.status_code == 404:
            return {
                "ip": ip,
                "found": False,
                "message": "IP not found in InternetDB",
            }

        resp.raise_for_status()

    data = resp.json()

    return {
        "ip": ip,
        "found": True,
        "hostnames": data.get("hostnames", []),
        "ports": data.get("ports", []),
        "cpes": data.get("cpes", []),
        "vulns": data.get("vulns", []),
        "tags": data.get("tags", []),
        "port_count": len(data.get("ports", [])),
        "vuln_count": len(data.get("vulns", [])),
    }


TOOLS = {
    "lookup": {
        "function": lookup_ip,
        "description": "Look up open ports, vulnerabilities, and metadata for an IP via Shodan InternetDB (free, no key).",
    },
}
