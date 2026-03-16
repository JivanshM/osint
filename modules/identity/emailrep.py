"""
EmailRep.io — Free Email Reputation & Identity Intelligence.
No API key needed for basic queries.
Provides reputation score, breach exposure, social profiles, and domain info.
"""
from __future__ import annotations

import httpx
import structlog

logger = structlog.get_logger()

BASE_URL = "https://emailrep.io"


def check_email(email: str) -> dict:
    """
    Check an email's reputation, breach history, and digital footprint.
    Free, no API key required.

    Returns: reputation, suspicious flag, references (breach count), profiles, domain info.
    """
    logger.info("EmailRep check", email=email)

    with httpx.Client(timeout=15.0) as client:
        resp = client.get(
            f"{BASE_URL}/{email}",
            headers={"Accept": "application/json", "User-Agent": "OSINT-Agent/1.0"},
        )
        resp.raise_for_status()

    data = resp.json()
    details = data.get("details", {})

    return {
        "email": email,
        "reputation": data.get("reputation", "unknown"),
        "suspicious": data.get("suspicious", False),
        "references": data.get("references", 0),
        "blacklisted": details.get("blacklisted", False),
        "malicious_activity": details.get("malicious_activity", False),
        "credentials_leaked": details.get("credentials_leaked", False),
        "data_breach": details.get("data_breach", False),
        "first_seen": details.get("first_seen"),
        "last_seen": details.get("last_seen"),
        "domain_exists": details.get("domain_exists"),
        "domain_reputation": details.get("domain_reputation"),
        "new_domain": details.get("new_domain"),
        "free_provider": details.get("free_provider"),
        "disposable": details.get("disposable"),
        "deliverable": details.get("deliverable"),
        "spoofable": details.get("spoofable"),
        "profiles": details.get("profiles", []),
    }


TOOLS = {
    "check_email": {
        "function": check_email,
        "description": "Check email reputation, breach exposure, and social profiles (free, no key needed).",
    },
}
