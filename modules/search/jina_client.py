"""
Jina.ai Reader — Rapid Single-Page Text Extraction.
FREE — no API key needed for basic usage.
"""
from __future__ import annotations

import httpx
import structlog

logger = structlog.get_logger()

READER_URL = "https://r.jina.ai"


def read_url(url: str) -> dict:
    """
    Convert a URL to clean text using Jina Reader. Free, no key needed.

    Args:
        url: The URL to extract text from
    """
    logger.info("Jina read", url=url)

    headers = {"Accept": "application/json"}

    with httpx.Client(timeout=30.0) as client:
        resp = client.get(f"{READER_URL}/{url}", headers=headers)
        resp.raise_for_status()

    data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}

    return {
        "url": url,
        "title": data.get("title", ""),
        "content": data.get("content", resp.text[:5000]),
        "description": data.get("description", ""),
    }


def search_web(query: str, num_results: int = 5) -> dict:
    """
    Web search with extracted content via Jina. Free, no key needed.

    Args:
        query: Search query
        num_results: Number of results
    """
    logger.info("Jina search", query=query[:100])

    headers = {"Accept": "application/json"}

    with httpx.Client(timeout=30.0) as client:
        resp = client.get(f"https://s.jina.ai/{query}", headers=headers)
        resp.raise_for_status()

    data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}

    return {
        "query": query,
        "results": data.get("data", [])[:num_results],
    }


TOOLS = {
    "read": {
        "function": read_url,
        "description": "Convert a URL to clean text using Jina.ai Reader (free, no key).",
    },
    "search": {
        "function": search_web,
        "description": "Web search with content extraction via Jina.ai (free, no key).",
    },
}
