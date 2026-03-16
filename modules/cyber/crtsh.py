"""
CRT.SH — Certificate Transparency Log Search.
Free, no API key. Discover subdomains via SSL certificate records.
"""
from __future__ import annotations

import httpx
import structlog

logger = structlog.get_logger()


def search_certificates(domain: str) -> dict:
    """
    Find all SSL certificates issued for a domain (incl. subdomains).
    Uses Certificate Transparency logs — completely free.

    Args:
        domain: Target domain (e.g., "example.com")
    """
    logger.info("CRT.SH certificate search", domain=domain)

    with httpx.Client(timeout=30.0) as client:
        resp = client.get(
            f"https://crt.sh/?q=%.{domain}&output=json",
        )
        resp.raise_for_status()

    certs = resp.json()

    # Dedupe subdomains
    subdomains = set()
    cert_entries = []
    for c in certs[:200]:
        name = c.get("name_value", "")
        for sub in name.split("\n"):
            sub = sub.strip().lower()
            if sub and "*" not in sub:
                subdomains.add(sub)

        cert_entries.append({
            "id": c.get("id"),
            "issuer": c.get("issuer_name"),
            "common_name": c.get("common_name"),
            "name_value": name,
            "not_before": c.get("not_before"),
            "not_after": c.get("not_after"),
        })

    return {
        "domain": domain,
        "unique_subdomains": sorted(subdomains),
        "subdomain_count": len(subdomains),
        "certificate_count": len(certs),
        "certificates": cert_entries[:50],
    }


TOOLS = {
    "search": {
        "function": search_certificates,
        "description": "Discover subdomains and SSL certificates for a domain via CRT.SH (free, no key).",
    },
}
