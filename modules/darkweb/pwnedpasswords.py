"""
Breach Intelligence — Dark Web Exposure Check.
FREE — uses HaveIBeenPwned and free breach databases to check exposure.
"""
from __future__ import annotations

import hashlib
import httpx
import structlog

logger = structlog.get_logger()


def check_breach_exposure(email: str) -> dict:
    """
    Check if an email has appeared in known data breaches.
    Indicates potential dark web exposure.

    Args:
        email: Email address to check
    """
    logger.info("Breach exposure check", email=email[:5] + "***")

    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.get(f"https://haveibeenpwned.com/unifiedsearch/{email}")

            if resp.status_code == 404:
                return {
                    "email": email,
                    "exposed": False,
                    "breach_count": 0,
                    "breaches": [],
                    "paste_count": 0,
                }

            resp.raise_for_status()
            data = resp.json()

        breaches = data.get("Breaches", [])
        pastes = data.get("Pastes", [])

        return {
            "email": email,
            "exposed": len(breaches) > 0,
            "breach_count": len(breaches),
            "breaches": [
                {
                    "name": b.get("Name"),
                    "domain": b.get("Domain"),
                    "date": b.get("BreachDate"),
                    "pwn_count": b.get("PwnCount"),
                    "data_classes": b.get("DataClasses", []),
                    "is_verified": b.get("IsVerified"),
                }
                for b in breaches[:20]
            ],
            "paste_count": len(pastes),
            "risk_level": "HIGH" if len(breaches) > 5 else "MEDIUM" if len(breaches) > 0 else "LOW",
        }
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 429:
            return {"email": email, "error": "Rate limited — try again later", "exposed": None}
        raise


def check_password_breach(password: str) -> dict:
    """
    Check if a password has been exposed in breaches using k-anonymity.
    Only the first 5 chars of the SHA-1 hash are sent to the API.

    Args:
        password: The password to check
    """
    logger.info("Password breach check (k-anonymity)")

    sha1 = hashlib.sha1(password.encode("utf-8")).hexdigest().upper()
    prefix = sha1[:5]
    suffix = sha1[5:]

    with httpx.Client(timeout=15.0) as client:
        resp = client.get(f"https://api.pwnedpasswords.com/range/{prefix}")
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
        "risk_level": "CRITICAL" if count > 100 else "HIGH" if count > 0 else "SAFE",
    }


TOOLS = {
    "check_email": {
        "function": check_breach_exposure,
        "description": "Check email exposure in data breaches (dark web indicator, free).",
    },
    "check_password": {
        "function": check_password_breach,
        "description": "Check if password was leaked in breaches using k-anonymity (free).",
    },
}
