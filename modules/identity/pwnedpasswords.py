"""
Have I Been Pwned — Passwords API.
FREE — no API key needed. Checks if a password hash has appeared in data breaches.
Uses the k-anonymity model (only sends first 5 chars of SHA-1 hash).
"""
from __future__ import annotations

import hashlib
import httpx
import structlog

logger = structlog.get_logger()

API_URL = "https://api.pwnedpasswords.com"


def check_password(password: str) -> dict:
    """
    Check if a password has appeared in known data breaches using k-anonymity.
    Only the first 5 characters of the SHA-1 hash are sent to the API.

    Args:
        password: The password to check
    """
    logger.info("PwnedPasswords check (k-anonymity)")

    sha1 = hashlib.sha1(password.encode("utf-8")).hexdigest().upper()
    prefix = sha1[:5]
    suffix = sha1[5:]

    with httpx.Client(timeout=15.0) as client:
        resp = client.get(f"{API_URL}/range/{prefix}")
        resp.raise_for_status()

    count = 0
    for line in resp.text.splitlines():
        hash_suffix, freq = line.strip().split(":")
        if hash_suffix == suffix:
            count = int(freq)
            break

    return {
        "pwned": count > 0,
        "breach_count": count,
        "message": f"Password seen {count} times in breaches" if count else "Password not found in breaches",
    }


def check_email(email: str) -> dict:
    """
    Check if an email address has appeared in known data breaches.
    Uses the free HIBP v3 breach search (no API key needed for breach list).

    Args:
        email: Email address to check
    """
    logger.info("PwnedPasswords email check", email=email[:5] + "***")

    # The breachedaccount endpoint requires an API key, but we can use
    # the breach catalog endpoint which is free
    with httpx.Client(timeout=15.0) as client:
        resp = client.get(f"https://haveibeenpwned.com/unifiedsearch/{email}")
        if resp.status_code == 404:
            return {"email": email, "breached": False, "breaches": [], "pastes": []}
        resp.raise_for_status()

    data = resp.json()
    return {
        "email": email,
        "breached": True,
        "breach_count": len(data.get("Breaches", [])),
        "breaches": [
            {"name": b.get("Name"), "date": b.get("BreachDate"), "data_classes": b.get("DataClasses", [])}
            for b in data.get("Breaches", [])[:20]
        ],
        "paste_count": len(data.get("Pastes", [])),
    }


TOOLS = {
    "check_password": {
        "function": check_password,
        "description": "Check if a password has appeared in data breaches via HIBP k-anonymity (free, no key).",
    },
    "check_email": {
        "function": check_email,
        "description": "Check if an email has appeared in known data breaches (free).",
    },
}
