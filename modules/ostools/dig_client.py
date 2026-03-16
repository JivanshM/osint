"""
DNS Lookup — DNS Record Enumeration.
Uses nslookup (available on all Windows systems) as primary tool.
Falls back to dnspython library for structured results.
FREE — no API key needed.
"""
from __future__ import annotations

import re
import subprocess
import structlog

logger = structlog.get_logger()

# Record types we support
DEFAULT_RECORD_TYPES = ["A", "AAAA", "MX", "TXT", "NS", "CNAME", "SOA"]


def _nslookup_query(domain: str, record_type: str, timeout: int = 15) -> list[str]:
    """Run nslookup for a specific record type and parse results."""
    try:
        cmd = ["nslookup", "-type=" + record_type, domain]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
        )
        output = result.stdout + result.stderr
        records = []

        if record_type == "A":
            # Extract IPv4 addresses after "Addresses:" or "Address:" lines
            in_answer = False
            for line in output.split("\n"):
                line = line.strip()
                if "Name:" in line and domain.lower() in line.lower():
                    in_answer = True
                if in_answer and ("Address" in line or "Addresses" in line):
                    # Extract IP from "Address: x.x.x.x" or "Addresses: x.x.x.x"
                    parts = line.split(":", 1)
                    if len(parts) == 2:
                        for ip in parts[1].strip().split(","):
                            ip = ip.strip()
                            if re.match(r"^\d+\.\d+\.\d+\.\d+$", ip):
                                records.append(ip)
                # Also catch standalone IPs in the answers section
                if in_answer and re.match(r"^\d+\.\d+\.\d+\.\d+$", line):
                    records.append(line)

        elif record_type == "AAAA":
            in_answer = False
            for line in output.split("\n"):
                line = line.strip()
                if "Name:" in line and domain.lower() in line.lower():
                    in_answer = True
                if in_answer and ":" in line and "." not in line.split(":")[-1]:
                    addr = line.split(":", 1)[-1].strip() if "Address" in line else ""
                    if addr and re.match(r"^[0-9a-fA-F:]+$", addr):
                        records.append(addr)

        elif record_type == "MX":
            for line in output.split("\n"):
                line = line.strip()
                if "mail exchanger" in line.lower() or "MX preference" in line.lower():
                    records.append(line)
                elif "exchange" in line.lower():
                    records.append(line)

        elif record_type == "TXT":
            for line in output.split("\n"):
                line = line.strip()
                if "text" in line.lower() or line.startswith('"'):
                    records.append(line)

        elif record_type == "NS":
            for line in output.split("\n"):
                line = line.strip()
                if "nameserver" in line.lower():
                    records.append(line.split("=")[-1].strip() if "=" in line else line)

        elif record_type == "CNAME":
            for line in output.split("\n"):
                line = line.strip()
                if "canonical name" in line.lower() or "CNAME" in line:
                    records.append(line.split("=")[-1].strip() if "=" in line else line)

        elif record_type == "SOA":
            soa_lines = []
            capture = False
            for line in output.split("\n"):
                line = line.strip()
                if "primary name server" in line.lower() or "origin" in line.lower():
                    capture = True
                if capture and line:
                    soa_lines.append(line)
            records = soa_lines[:6] if soa_lines else []

        return records

    except Exception:
        return []


def query_dns(domain: str, record_types: list[str] | None = None, timeout: int = 15) -> dict:
    """
    Query DNS records for a domain using nslookup (Windows) or dnspython.

    Args:
        domain: Domain to query (e.g., "example.com")
        record_types: List of record types to query. Default: A, AAAA, MX, TXT, NS, CNAME, SOA
        timeout: Max seconds per query
    """
    logger.info("DNS query", domain=domain)
    types = record_types or DEFAULT_RECORD_TYPES

    # Try dnspython first (more structured)
    try:
        import dns.resolver
        results = {}
        for rtype in types:
            try:
                answers = dns.resolver.resolve(domain, rtype)
                results[rtype] = [str(rdata) for rdata in answers]
            except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN):
                results[rtype] = []
            except dns.resolver.NoNameservers:
                results[rtype] = []
            except Exception:
                results[rtype] = []

        total = sum(len(v) for v in results.values())
        return {
            "domain": domain,
            "total_records": total,
            "records": results,
            "method": "dnspython",
        }
    except ImportError:
        pass

    # Fallback: nslookup (built into Windows)
    results = {}
    for rtype in types:
        records = _nslookup_query(domain, rtype, timeout=timeout)
        results[rtype] = records

    total = sum(len(v) for v in results.values())
    return {
        "domain": domain,
        "total_records": total,
        "records": results,
        "method": "nslookup",
    }


def reverse_dns(ip: str, timeout: int = 15) -> dict:
    """
    Reverse DNS lookup for an IP address.

    Args:
        ip: IP address to look up
        timeout: Max seconds to wait
    """
    logger.info("Reverse DNS lookup", ip=ip)

    # Try dnspython
    try:
        import dns.reversename
        import dns.resolver
        rev_name = dns.reversename.from_address(ip)
        answers = dns.resolver.resolve(rev_name, "PTR")
        hostnames = [str(rdata) for rdata in answers]
        return {"ip": ip, "hostnames": hostnames, "found": bool(hostnames), "method": "dnspython"}
    except ImportError:
        pass
    except Exception:
        pass

    # Fallback: nslookup
    try:
        result = subprocess.run(
            ["nslookup", ip],
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
        )
        output = result.stdout
        hostnames = []
        for line in output.split("\n"):
            line = line.strip()
            if "name" in line.lower() and "=" in line:
                hostnames.append(line.split("=")[-1].strip().rstrip("."))
            elif "Name:" in line:
                hostnames.append(line.split(":", 1)[-1].strip())

        return {"ip": ip, "hostnames": hostnames, "found": bool(hostnames), "method": "nslookup"}
    except Exception as e:
        return {"ip": ip, "hostnames": [], "found": False, "error": str(e)}


TOOLS = {
    "query": {
        "function": query_dns,
        "description": "Query DNS records (A, AAAA, MX, TXT, NS, CNAME, SOA) for a domain. Free, uses nslookup.",
    },
    "reverse": {
        "function": reverse_dns,
        "description": "Reverse DNS lookup — find hostnames for an IP address. Free.",
    },
}
