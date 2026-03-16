"""
SearXNG — Open-Source Meta-Search Engine.
Aggregates results from 70+ search engines. Self-hostable or use public instances.
100% free, no API key required.
"""
from __future__ import annotations

import httpx
import structlog

from config.settings import settings

logger = structlog.get_logger()


def search(
    query: str,
    num_results: int = 10,
    categories: str = "general",
    language: str = "en",
    time_range: str = "",
    engines: str = "",
) -> dict:
    """
    Meta-search via SearXNG — aggregates Google, Bing, DuckDuckGo, Wikipedia, etc.

    Args:
        query: Search query
        num_results: Number of results desired
        categories: general, images, news, science, files, social media, music, videos, it
        language: Language code (en, fr, de, etc.)
        time_range: day, week, month, year
        engines: Comma-separated engine list (google, bing, duckduckgo, wikipedia, etc.)
    """
    logger.info("SearXNG search", query=query[:100], categories=categories)

    base_url = settings.searxng_base_url.rstrip("/")
    params = {
        "q": query,
        "format": "json",
        "categories": categories,
        "language": language,
        "pageno": 1,
    }
    if time_range:
        params["time_range"] = time_range
    if engines:
        params["engines"] = engines

    with httpx.Client(timeout=30.0) as client:
        resp = client.get(f"{base_url}/search", params=params)
        resp.raise_for_status()

    data = resp.json()
    results = data.get("results", [])[:num_results]

    return {
        "query": query,
        "result_count": len(results),
        "results": [
            {
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "content": r.get("content", "")[:500],
                "engine": r.get("engine", ""),
                "category": r.get("category", ""),
                "published_date": r.get("publishedDate"),
                "score": r.get("score", 0),
            }
            for r in results
        ],
        "suggestions": data.get("suggestions", []),
    }


def search_news(query: str, num_results: int = 15) -> dict:
    """Search news articles via SearXNG."""
    return search(query, num_results=num_results, categories="news")


def search_science(query: str, num_results: int = 10) -> dict:
    """Search scientific/academic sources via SearXNG."""
    return search(query, num_results=num_results, categories="science")


def search_social(query: str, num_results: int = 10) -> dict:
    """Search social media via SearXNG."""
    return search(query, num_results=num_results, categories="social media")


TOOLS = {
    "search": {
        "function": search,
        "description": "Meta-search across 70+ engines (Google, Bing, DuckDuckGo, etc.) via SearXNG. Free, no key.",
    },
    "search_news": {
        "function": search_news,
        "description": "Search news articles across multiple news aggregators.",
    },
    "search_science": {
        "function": search_science,
        "description": "Search academic and scientific sources.",
    },
    "search_social": {
        "function": search_social,
        "description": "Search social media platforms.",
    },
}
