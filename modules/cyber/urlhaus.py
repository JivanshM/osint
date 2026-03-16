"""
URLhaus — Malware URL Database by abuse.ch.
FREE — no API key needed. Check if URLs/domains/IPs are associated with malware distribution.
"""
from __future__ import annotations

import httpx
import structlog

logger = structlog.get_logger()

API_URL = "https://urlhaus-api.abuse.ch/v1"


def check_url(url: str) -> dict:
    """
    Check if a URL is associated with malware distribution.

    Args:
        url: The URL to check
    """
    logger.info("URLhaus URL check", url=url[:60])

    with httpx.Client(timeout=15.0) as client:
        resp = client.post(f"{API_URL}/url/", data={"url": url})
        resp.raise_for_status()

    data = resp.json()
    return {
        "url": url,
        "query_status": data.get("query_status"),
        "threat": data.get("threat", ""),
        "url_status": data.get("url_status", ""),
        "date_added": data.get("date_added", ""),
        "tags": data.get("tags", []),
        "payloads": [
            {
                "filename": p.get("filename"),
                "file_type": p.get("file_type"),
                "signature": p.get("signature"),
            }
            for p in (data.get("payloads") or [])[:10]
        ],
    }


def check_host(host: str) -> dict:
    """
    Check if a domain or IP is associated with malware distribution.

    Args:
        host: Domain name or IP address
    """
    logger.info("URLhaus host check", host=host)

    with httpx.Client(timeout=15.0) as client:
        resp = client.post(f"{API_URL}/host/", data={"host": host})
        resp.raise_for_status()

    data = resp.json()
    urls = data.get("urls", []) or []
    return {
        "host": host,
        "query_status": data.get("query_status"),
        "url_count": data.get("url_count", 0),
        "urls_online": data.get("urls_online", 0),
        "blacklists": data.get("blacklists", {}),
        "recent_urls": [
            {
                "url": u.get("url", ""),
                "url_status": u.get("url_status", ""),
                "threat": u.get("threat", ""),
                "date_added": u.get("date_added", ""),
            }
            for u in urls[:15]
        ],
    }


def search_tag(tag: str) -> dict:
    """
    Search URLhaus by malware tag (e.g., 'elf', 'doc', 'Emotet').

    Args:
        tag: Malware tag to search for
    """
    logger.info("URLhaus tag search", tag=tag)

    with httpx.Client(timeout=15.0) as client:
        resp = client.post(f"{API_URL}/tag/{tag}/", data={"tag": tag})
        resp.raise_for_status()

    data = resp.json()
    urls = data.get("urls", []) or []
    return {
        "tag": tag,
        "query_status": data.get("query_status"),
        "url_count": len(urls),
        "urls": [
            {
                "url": u.get("url", ""),
                "url_status": u.get("url_status", ""),
                "date_added": u.get("date_added", ""),
                "threat": u.get("threat", ""),
            }
            for u in urls[:20]
        ],
    }


TOOLS = {
    "check_url": {
        "function": check_url,
        "description": "Check if a URL is associated with malware via URLhaus (free, no key).",
    },
    "check_host": {
        "function": check_host,
        "description": "Check if a host/IP is associated with malware via URLhaus (free, no key).",
    },
    "search_tag": {
        "function": search_tag,
        "description": "Search URLhaus for malware by tag (free, no key).",
    },
}
