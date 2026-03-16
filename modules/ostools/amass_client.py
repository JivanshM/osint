"""
Amass — OWASP Attack Surface Mapping & Subdomain Enumeration.
Uses 50+ data sources for comprehensive subdomain discovery.
Install: Download from https://github.com/owasp-amass/amass/releases
FREE — no API key needed for passive enumeration.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import structlog

logger = structlog.get_logger()


def enum_subdomains(
    domain: str,
    passive_only: bool = True,
    timeout: int = 180,
) -> dict:
    """
    Enumerate subdomains for a domain using OWASP Amass.

    Args:
        domain: Target domain (e.g., "example.com")
        passive_only: If True, only passive enumeration (no DNS brute-force)
        timeout: Max seconds to wait
    """
    logger.info("Amass subdomain enumeration", domain=domain, passive=passive_only)

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            output_file = os.path.join(tmpdir, "amass_results.json")

            cmd = ["amass", "enum", "-d", domain, "-json", output_file]
            if passive_only:
                cmd.append("-passive")

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                shell=False,
                cwd=tmpdir,
            )

            subdomains = set()
            records = []

            # Parse JSON Lines output
            if os.path.exists(output_file):
                with open(output_file, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            entry = json.loads(line)
                            name = entry.get("name", "")
                            if name:
                                subdomains.add(name.lower())
                                records.append({
                                    "subdomain": name,
                                    "addresses": entry.get("addresses", []),
                                    "source": entry.get("source", ""),
                                    "tag": entry.get("tag", ""),
                                })
                        except json.JSONDecodeError:
                            continue

            # Fallback: parse stdout
            if not subdomains and result.stdout:
                for line in result.stdout.strip().split("\n"):
                    line = line.strip()
                    if line and "." in line and " " not in line:
                        subdomains.add(line.lower())

            sorted_subs = sorted(subdomains)
            return {
                "domain": domain,
                "passive_only": passive_only,
                "subdomain_count": len(sorted_subs),
                "subdomains": sorted_subs,
                "detailed_records": records[:200],
            }

    except FileNotFoundError:
        logger.warning("Amass not installed")
        return {
            "domain": domain,
            "error": "amass not installed. Download from https://github.com/owasp-amass/amass/releases",
            "subdomains": [],
            "subdomain_count": 0,
        }
    except subprocess.TimeoutExpired:
        return {
            "domain": domain,
            "error": f"Amass timed out after {timeout}s",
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
    "enum": {
        "function": enum_subdomains,
        "description": "Enumerate subdomains using OWASP Amass (50+ data sources, passive/active). Free.",
    },
}
