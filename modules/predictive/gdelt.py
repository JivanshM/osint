"""
GDELT — Global Database of Events, Language, and Tone.
Monitors 60,000+ news sources in 100+ languages in real-time.
Updates every 15 minutes. Free, no API key required.
"""
from __future__ import annotations

import httpx
import structlog

logger = structlog.get_logger()

DOC_API = "https://api.gdeltproject.org/api/v2/doc/doc"
GEO_API = "https://api.gdeltproject.org/api/v2/geo/geo"
TV_API = "https://api.gdeltproject.org/api/v2/tv/tv"


def search_news(
    query: str,
    mode: str = "artlist",
    max_records: int = 75,
    timespan: str = "30d",
    source_country: str = "",
    source_lang: str = "",
    tone: str = "",
) -> dict:
    """
    Search global news articles via GDELT DOC API.

    Args:
        query: Search terms (supports boolean operators: AND, OR, NOT)
        mode: artlist (articles), timeline (time series), tonechart, wordcloud
        max_records: Max results (up to 250)
        timespan: Time range (e.g., "7d", "30d", "1y")
        source_country: Filter by source country code (e.g., "US", "IN")
        source_lang: Filter by language (e.g., "English", "Hindi")
        tone: Tone filter — "positive", "negative", or range like "-5:-1"
    """
    logger.info("GDELT news search", query=query[:100])

    params = {
        "query": query,
        "mode": mode,
        "maxrecords": max_records,
        "timespan": timespan,
        "format": "json",
    }
    if source_country:
        params["sourcecountry"] = source_country
    if source_lang:
        params["sourcelang"] = source_lang
    if tone:
        params["tone"] = tone

    with httpx.Client(timeout=30.0) as client:
        resp = client.get(DOC_API, params=params)
        resp.raise_for_status()

    data = resp.json()
    articles = data.get("articles", [])

    return {
        "query": query,
        "timespan": timespan,
        "article_count": len(articles),
        "articles": [
            {
                "title": a.get("title"),
                "url": a.get("url"),
                "source": a.get("domain"),
                "language": a.get("language"),
                "country": a.get("sourcecountry"),
                "tone": a.get("tone"),
                "date": a.get("seendate"),
            }
            for a in articles[:50]
        ],
    }


def geographic_search(
    query: str,
    timespan: str = "7d",
    mode: str = "pointdata",
) -> dict:
    """
    Geographic search — find where events are happening on a map.

    Args:
        query: Search terms
        timespan: Time range
        mode: pointdata, heatmap, etc.
    """
    logger.info("GDELT geo search", query=query[:100])

    with httpx.Client(timeout=30.0) as client:
        resp = client.get(
            GEO_API,
            params={
                "query": query,
                "timespan": timespan,
                "mode": mode,
                "format": "json",
            },
        )
        resp.raise_for_status()

    return resp.json()


def tone_analysis(query: str, timespan: str = "30d") -> dict:
    """
    Analyze the emotional tone of coverage for a topic over time.
    Uses GDELT's sentiment analysis across 100+ languages.

    Args:
        query: Topic to analyze
        timespan: Time range for analysis
    """
    logger.info("GDELT tone analysis", query=query[:100])

    with httpx.Client(timeout=30.0) as client:
        resp = client.get(
            DOC_API,
            params={
                "query": query,
                "mode": "tonechart",
                "timespan": timespan,
                "format": "json",
            },
        )
        resp.raise_for_status()

    return {"query": query, "timespan": timespan, "tone_data": resp.json()}


TOOLS = {
    "search_news": {
        "function": search_news,
        "description": "Search 60K+ global news sources via GDELT. Supports tone/language/country filters.",
    },
    "geo_search": {
        "function": geographic_search,
        "description": "Geographic event mapping — find where events are happening globally.",
    },
    "tone_analysis": {
        "function": tone_analysis,
        "description": "Analyze emotional tone of global media coverage for a topic over time.",
    },
}
