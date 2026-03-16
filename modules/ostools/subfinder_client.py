"""
Subfinder — Fast Passive Subdomain Discovery (ProjectDiscovery).
Uses 20+ passive sources for quick subdomain enumeration.
Install: Download from https://github.com/projectdiscovery/subfinder/releases
FREE — no API key needed for base functionality.
"""
from __future__ import annotations

import json
import subprocess
import structlog

logger = structlog.get_logger()


def find_subdomains(
    domain: str,
    timeout: int = 90,
    sources: str = "",
) -> dict:
    """
    Find subdomains for a domain using Subfinder (passive sources).

    Args:
        domain: Target domain (e.g., "example.com")
        timeout: Max seconds to wait
        sources: Comma-separated sources to use (empty = all defaults)
    """
    logger.info("Subfinder subdomain discovery", domain=domain)

    try:
        cmd = ["subfinder", "-d", domain, "-json", "-silent"]
        if sources:
            cmd.extend(["-sources", sources])

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
        )

        subdomains = set()
        details = []

        # Parse JSON lines output
        for line in result.stdout.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                host = entry.get("host", "")
                if host:
                    subdomains.add(host.lower())
                    details.append({
                        "subdomain": host,
                        "source": entry.get("source", ""),
                        "input": entry.get("input", ""),
                    })
            except json.JSONDecodeError:
                # Plain text fallback
                if "." in line and " " not in line:
                    subdomains.add(line.lower())

        sorted_subs = sorted(subdomains)
        # Deduplicate details by subdomain
        seen = set()
        unique_details = []
        for d in details:
            if d["subdomain"] not in seen:
                seen.add(d["subdomain"])
                unique_details.append(d)

        return {
            "domain": domain,
            "subdomain_count": len(sorted_subs),
            "subdomains": sorted_subs,
            "details": unique_details[:200],
        }

    except FileNotFoundError:
        logger.warning("Subfinder not installed")
        return {
            "domain": domain,
            "error": "subfinder not installed. Download from https://github.com/projectdiscovery/subfinder/releases",
            "subdomains": [],
            "subdomain_count": 0,
        }
    except subprocess.TimeoutExpired:
        return {
            "domain": domain,
            "error": f"Subfinder timed out after {timeout}s",
            "subdomains": [],
            "subdomain_count": 0,
        }
    except Exception as e:
        return {
            "domain": domain,
            "error": str(e),
            "subdomains": [],
            "subdomain_count": 0,
        }


TOOLS = {
    "find": {
        "function": find_subdomains,
        "description": "Fast passive subdomain discovery using Subfinder (20+ sources). Free.",
    },
}
