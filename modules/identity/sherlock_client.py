"""
Sherlock — Open-Source Username Lookup.
Finds accounts by username across 400+ social platforms.
Runs locally via subprocess — no API key needed.
pip install sherlock-project
"""
from __future__ import annotations

import subprocess
import json
import tempfile
import os
import structlog

logger = structlog.get_logger()


def lookup_username(username: str, timeout: int = 60) -> dict:
    """
    Search for a username across 400+ social networks using Sherlock.

    Args:
        username: Username to search for
        timeout: Max seconds to wait
    """
    logger.info("Sherlock username lookup", username=username)

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            output_file = os.path.join(tmpdir, f"{username}.json")

            result = subprocess.run(
                [
                    "python", "-m", "sherlock_project",
                    username,
                    "--json", output_file,
                    "--timeout", "10",
                    "--print-found",
                ],
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=tmpdir,
            )

            accounts = []
            if os.path.exists(output_file):
                with open(output_file, "r") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        for site, info in data.items():
                            if isinstance(info, dict) and info.get("status") == "Claimed":
                                accounts.append({
                                    "platform": site,
                                    "url": info.get("url_user", ""),
                                })

            # Parse stdout as fallback
            if not accounts and result.stdout:
                for line in result.stdout.strip().split("\n"):
                    line = line.strip()
                    if line.startswith("[+]") or "http" in line:
                        accounts.append({"platform": "unknown", "url": line})

            return {
                "username": username,
                "accounts_found": len(accounts),
                "accounts": accounts[:100],
            }

    except FileNotFoundError:
        logger.warning("Sherlock not installed. Install: pip install sherlock-project")
        return {
            "username": username,
            "accounts_found": 0,
            "error": "sherlock not installed. Run: pip install sherlock-project",
            "accounts": [],
        }
    except subprocess.TimeoutExpired:
        return {"username": username, "accounts_found": 0, "error": "Timeout", "accounts": []}
    except Exception as e:
        return {"username": username, "accounts_found": 0, "error": str(e), "accounts": []}


TOOLS = {
    "username_lookup": {
        "function": lookup_username,
        "description": "Find accounts by username across 400+ social platforms using Sherlock (free, local).",
    },
}
