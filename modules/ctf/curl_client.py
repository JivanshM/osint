"""
HTTP Client — Flexible HTTP requests for web recon and exploitation.
Pure Python using httpx. No external tools needed.
"""
from __future__ import annotations

import structlog
import httpx
import re

logger = structlog.get_logger()

# Patterns to detect CTF flags
FLAG_PATTERNS = [
    r"(?:flag|FLAG|Flag)\{[^}]+\}",
    r"(?:ctf|CTF)\{[^}]+\}",
    r"(?:key|KEY)\{[^}]+\}",
    r"(?:THM|thm)\{[^}]+\}",
    r"(?:HTB|htb)\{[^}]+\}",
    r"(?:picoCTF)\{[^}]+\}",
    r"[0-9a-f]{32}",  # MD5 hash (common flag format)
]


def http_request(
    url: str,
    method: str = "GET",
    headers: dict | None = None,
    data: str = "",
    cookies: dict | None = None,
    follow_redirects: bool = True,
    timeout: int = 15,
) -> dict:
    """
    Make an HTTP request and return detailed response info.

    Args:
        url: Target URL
        method: HTTP method (GET, POST, PUT, DELETE, HEAD, OPTIONS)
        headers: Custom headers dict
        data: Request body data (for POST/PUT)
        cookies: Cookies dict
        follow_redirects: Whether to follow redirects
        timeout: Request timeout in seconds
    """
    logger.info("HTTP request", url=url, method=method)

    try:
        with httpx.Client(timeout=timeout, follow_redirects=follow_redirects, verify=False) as client:
            req_kwargs = {
                "method": method.upper(),
                "url": url,
            }
            if headers:
                req_kwargs["headers"] = headers
            if data:
                if isinstance(data, dict):
                    req_kwargs["data"] = data
                else:
                    req_kwargs["content"] = data
            if cookies:
                req_kwargs["cookies"] = cookies

            resp = client.request(**req_kwargs)

            body = resp.text
            # Check for flags in response
            flags_found = []
            for pattern in FLAG_PATTERNS:
                matches = re.findall(pattern, body)
                if matches:
                    flags_found.extend(matches)

            return {
                "url": str(resp.url),
                "status_code": resp.status_code,
                "headers": dict(resp.headers),
                "body_length": len(body),
                "body": body[:5000],  # Limit body size
                "flags_found": list(set(flags_found)),
                "cookies": dict(resp.cookies),
                "redirect_history": [str(r.url) for r in resp.history],
            }

    except Exception as e:
        return {
            "url": url,
            "error": str(e),
            "status_code": 0,
        }


def grab_banner(target: str, port: int = 80) -> dict:
    """
    Grab the HTTP banner/headers from a web server.

    Args:
        target: Target IP or hostname
        port: Target port
    """
    url = f"http://{target}:{port}/"
    return http_request(url, method="HEAD")


def check_methods(url: str) -> dict:
    """
    Check which HTTP methods are allowed on a URL.

    Args:
        url: Target URL
    """
    result = http_request(url, method="OPTIONS")
    allowed = result.get("headers", {}).get("allow", "")
    return {
        "url": url,
        "allowed_methods": [m.strip() for m in allowed.split(",") if m.strip()],
        "headers": result.get("headers", {}),
    }


TOOLS = {
    "request": {
        "function": http_request,
        "description": "Make HTTP requests (GET/POST/PUT) and analyze responses. Detects CTF flags automatically.",
    },
    "banner": {
        "function": grab_banner,
        "description": "Grab HTTP banner and headers from a web server.",
    },
    "check_methods": {
        "function": check_methods,
        "description": "Check which HTTP methods (GET, POST, PUT, DELETE, OPTIONS) are allowed on a URL.",
    },
}
