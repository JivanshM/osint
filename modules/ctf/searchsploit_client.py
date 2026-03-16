"""
Searchsploit — Exploit Database Search.
Uses searchsploit CLI if available, falls back to Exploit-DB web API.
FREE — no API key needed.
"""
from __future__ import annotations

import subprocess
import json
import structlog
import httpx

logger = structlog.get_logger()


def search_exploits(query: str, timeout: int = 30) -> dict:
    """
    Search for known exploits matching a service/version string.

    Args:
        query: Search query (e.g., "Apache 2.4.49", "vsftpd 2.3.4", "OpenSSH 7.2")
        timeout: Max seconds to wait
    """
    logger.info("Exploit search", query=query)

    # Try searchsploit CLI
    try:
        cmd = ["searchsploit", "--json", query]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if result.stdout.strip():
            data = json.loads(result.stdout)
            exploits = []
            for exploit in data.get("RESULTS_EXPLOIT", []):
                exploits.append({
                    "title": exploit.get("Title", ""),
                    "path": exploit.get("Path", ""),
                    "type": exploit.get("Type", ""),
                    "platform": exploit.get("Platform", ""),
                    "date": exploit.get("Date Published", ""),
                })
            return {
                "query": query,
                "exploits": exploits[:20],
                "total_found": len(exploits),
                "method": "searchsploit",
            }
    except (FileNotFoundError, subprocess.TimeoutExpired, json.JSONDecodeError):
        pass

    # Fallback: Search Exploit-DB via web
    try:
        with httpx.Client(timeout=timeout, verify=False) as client:
            resp = client.get(
                "https://exploits.shodan.io/api/search",
                params={"query": query},
                headers={"Accept": "application/json"},
            )
            if resp.status_code == 200:
                data = resp.json()
                exploits = []
                for item in data.get("matches", [])[:20]:
                    exploits.append({
                        "title": item.get("description", ""),
                        "id": item.get("id", ""),
                        "source": item.get("source", ""),
                        "platform": item.get("platform", {}).get("name", ""),
                        "type": item.get("type", ""),
                    })
                return {
                    "query": query,
                    "exploits": exploits,
                    "total_found": len(exploits),
                    "method": "shodan_exploits_api",
                }
    except Exception as e:
        logger.warning("Shodan exploits API failed", error=str(e))

    # Last fallback: Use Google search for exploits
    try:
        with httpx.Client(timeout=15, verify=False) as client:
            search_query = f"site:exploit-db.com {query}"
            resp = client.get(
                "https://www.google.com/search",
                params={"q": search_query, "num": 10},
                headers={"User-Agent": "Mozilla/5.0"},
            )
            # Just note that we tried
            return {
                "query": query,
                "exploits": [],
                "total_found": 0,
                "note": f"No searchsploit installed. Search Exploit-DB manually: https://www.exploit-db.com/search?q={query.replace(' ', '+')}",
                "method": "manual_search_suggested",
            }
    except Exception:
        pass

    return {
        "query": query,
        "exploits": [],
        "total_found": 0,
        "error": "No exploit search method available",
    }


TOOLS = {
    "search": {
        "function": search_exploits,
        "description": "Search for known exploits matching a service name and version (e.g., 'vsftpd 2.3.4').",
    },
}
