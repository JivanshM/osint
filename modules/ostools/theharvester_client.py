"""
theHarvester — Email, Subdomain, IP & URL Harvester.
Gathers OSINT from public sources (Google, Bing, etc.).
Install: pip install theHarvester
FREE — no API key needed for base functionality.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import structlog

logger = structlog.get_logger()

DEFAULT_SOURCES = "anubis,baidu,bing,certspotter,crtsh,dnsdumpster,duckduckgo,hackertarget,otx,rapiddns,subdomaincenter,threatminer,urlscan,yahoo"


def harvest(
    domain: str,
    sources: str = "",
    limit: int = 200,
    timeout: int = 120,
) -> dict:
    """
    Harvest emails, subdomains, IPs, and URLs from public sources.

    Args:
        domain: Target domain (e.g., "example.com")
        sources: Comma-separated data sources (default: free sources)
        limit: Max results per source
        timeout: Max seconds to wait
    """
    logger.info("theHarvester scan", domain=domain)

    src = sources or DEFAULT_SOURCES

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            output_base = os.path.join(tmpdir, "harvest")
            output_json = output_base + ".json"

            cmd = [
                "python", "-m", "theHarvester",
                "-d", domain,
                "-b", src,
                "-l", str(limit),
                "-f", output_base,
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                shell=False,
                cwd=tmpdir,
            )

            # Parse JSON output if available
            if os.path.exists(output_json):
                with open(output_json, "r", encoding="utf-8") as f:
                    data = json.load(f)

                emails = data.get("emails", [])
                hosts = data.get("hosts", [])
                ips = data.get("ips", [])
                asns = data.get("asns", [])
                interesting_urls = data.get("interesting_urls", [])

                return {
                    "domain": domain,
                    "sources": src,
                    "emails": emails,
                    "email_count": len(emails),
                    "subdomains": hosts,
                    "subdomain_count": len(hosts),
                    "ips": ips,
                    "ip_count": len(ips),
                    "asns": asns,
                    "interesting_urls": interesting_urls,
                }

            # Parse stdout as fallback
            stdout = result.stdout
            emails = []
            hosts = []
            ips = []

            section = None
            for line in stdout.split("\n"):
                line = line.strip()
                if "Emails found" in line:
                    section = "emails"
                    continue
                elif "Hosts found" in line:
                    section = "hosts"
                    continue
                elif "IPs found" in line:
                    section = "ips"
                    continue
                elif line.startswith("[") or line.startswith("---"):
                    continue

                if section == "emails" and "@" in line:
                    emails.append(line)
                elif section == "hosts" and line:
                    hosts.append(line)
                elif section == "ips" and line:
                    ips.append(line)

            return {
                "domain": domain,
                "sources": src,
                "emails": emails,
                "email_count": len(emails),
                "subdomains": hosts,
                "subdomain_count": len(hosts),
                "ips": ips,
                "ip_count": len(ips),
                "asns": [],
                "interesting_urls": [],
            }

    except FileNotFoundError:
        logger.warning("theHarvester not installed")
        return {
            "domain": domain,
            "error": "theHarvester not installed. Run: pip install theHarvester",
            "emails": [],
            "subdomains": [],
            "ips": [],
        }
    except subprocess.TimeoutExpired:
        return {
            "domain": domain,
            "error": f"theHarvester timed out after {timeout}s",
            "emails": [],
            "subdomains": [],
            "ips": [],
        }
    except Exception as e:
        return {
            "domain": domain,
            "error": str(e),
            "emails": [],
            "subdomains": [],
            "ips": [],
        }


TOOLS = {
    "harvest": {
        "function": harvest,
        "description": "Harvest emails, subdomains, and IPs from public sources using theHarvester (free, pip install).",
    },
}
