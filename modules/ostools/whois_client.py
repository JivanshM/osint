"""
WHOIS — Domain & IP Registration Lookup.
Wraps the system whois command via subprocess.
On Windows: uses python-whois library as primary, CLI whois as fallback.
FREE — no API key needed.
"""
from __future__ import annotations

import re
import subprocess
import structlog

logger = structlog.get_logger()


def _parse_whois_text(raw: str) -> dict:
    """Best-effort parser for raw WHOIS text output."""
    fields = {}
    patterns = {
        "domain_name": r"Domain Name:\s*(.+)",
        "registrar": r"Registrar:\s*(.+)",
        "creation_date": r"Creat(?:ion|ed) Date:\s*(.+)",
        "expiration_date": r"(?:Expir(?:ation|y) Date|Registry Expiry Date):\s*(.+)",
        "updated_date": r"Updated Date:\s*(.+)",
        "registrant_org": r"Registrant Organi[sz]ation:\s*(.+)",
        "registrant_country": r"Registrant Country:\s*(.+)",
        "registrant_state": r"Registrant State/Province:\s*(.+)",
        "name_servers": r"Name Server:\s*(.+)",
        "status": r"(?:Domain )?Status:\s*(.+)",
        "dnssec": r"DNSSEC:\s*(.+)",
        "registrar_url": r"Registrar URL:\s*(.+)",
        "registrar_abuse_email": r"Registrar Abuse Contact Email:\s*(.+)",
    }

    for key, pattern in patterns.items():
        matches = re.findall(pattern, raw, re.IGNORECASE)
        if matches:
            cleaned = [m.strip() for m in matches]
            fields[key] = cleaned if len(cleaned) > 1 else cleaned[0]

    return fields


def lookup_domain(domain: str, timeout: int = 30) -> dict:
    """
    WHOIS lookup for a domain name.

    Args:
        domain: Domain to look up (e.g., "google.com")
        timeout: Max seconds to wait
    """
    logger.info("WHOIS domain lookup", domain=domain)

    # Try python-whois first (works well on Windows without a whois binary)
    try:
        import whois as python_whois
        w = python_whois.whois(domain)
        result = {
            "domain": domain,
            "found": True,
            "registrar": w.registrar,
            "creation_date": str(w.creation_date) if w.creation_date else None,
            "expiration_date": str(w.expiration_date) if w.expiration_date else None,
            "updated_date": str(w.updated_date) if w.updated_date else None,
            "name_servers": w.name_servers if isinstance(w.name_servers, list) else [w.name_servers] if w.name_servers else [],
            "status": w.status if isinstance(w.status, list) else [w.status] if w.status else [],
            "registrant_org": getattr(w, "org", None),
            "registrant_country": getattr(w, "country", None),
            "dnssec": getattr(w, "dnssec", None),
            "emails": w.emails if isinstance(w.emails, list) else [w.emails] if w.emails else [],
        }
        # Clean None values from lists
        result["name_servers"] = [ns for ns in result["name_servers"] if ns]
        result["emails"] = [e for e in result["emails"] if e]
        return result
    except ImportError:
        pass
    except Exception as e:
        logger.debug("python-whois failed, falling back to CLI", error=str(e))

    # Fallback: CLI whois
    try:
        result = subprocess.run(
            ["whois", domain],
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
        )

        raw = result.stdout
        if not raw.strip():
            return {"domain": domain, "found": False, "error": "Empty WHOIS response"}

        parsed = _parse_whois_text(raw)
        parsed["domain"] = domain
        parsed["found"] = bool(parsed.get("registrar") or parsed.get("domain_name"))
        parsed["raw_length"] = len(raw)
        return parsed

    except FileNotFoundError:
        return {
            "domain": domain,
            "found": False,
            "error": "whois not available. Install python-whois: pip install python-whois",
        }
    except subprocess.TimeoutExpired:
        return {"domain": domain, "found": False, "error": f"WHOIS timed out after {timeout}s"}
    except Exception as e:
        return {"domain": domain, "found": False, "error": str(e)}


def lookup_ip(ip: str, timeout: int = 30) -> dict:
    """
    WHOIS lookup for an IP address.

    Args:
        ip: IP address to look up
        timeout: Max seconds to wait
    """
    logger.info("WHOIS IP lookup", ip=ip)

    # Try python-whois (ipwhois for IPs)
    try:
        from ipwhois import IPWhois
        obj = IPWhois(ip)
        result = obj.lookup_rdap(depth=1)
        return {
            "ip": ip,
            "found": True,
            "asn": result.get("asn"),
            "asn_description": result.get("asn_description"),
            "asn_country_code": result.get("asn_country_code"),
            "network_name": result.get("network", {}).get("name"),
            "network_cidr": result.get("asn_cidr"),
            "registrant": result.get("network", {}).get("name"),
        }
    except ImportError:
        pass
    except Exception as e:
        logger.debug("ipwhois failed, falling back to CLI", error=str(e))

    # Fallback: CLI
    try:
        result = subprocess.run(
            ["whois", ip],
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
        )
        raw = result.stdout
        parsed = _parse_whois_text(raw)
        parsed["ip"] = ip
        parsed["found"] = bool(raw.strip())
        return parsed
    except FileNotFoundError:
        return {
            "ip": ip,
            "found": False,
            "error": "whois not available. Install ipwhois: pip install ipwhois",
        }
    except Exception as e:
        return {"ip": ip, "found": False, "error": str(e)}


TOOLS = {
    "domain_lookup": {
        "function": lookup_domain,
        "description": "WHOIS registration lookup for a domain (registrar, dates, nameservers, org). Free.",
    },
    "ip_lookup": {
        "function": lookup_ip,
        "description": "WHOIS registration/ASN lookup for an IP address. Free.",
    },
}
