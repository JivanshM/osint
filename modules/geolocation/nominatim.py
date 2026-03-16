"""
Nominatim — Free Geocoding via OpenStreetMap.
No API key required. Converts addresses to coordinates and vice versa.
"""
from __future__ import annotations

import httpx
import structlog

logger = structlog.get_logger()

BASE_URL = "https://nominatim.openstreetmap.org"
HEADERS = {"User-Agent": "OSINT-Agent/1.0"}


def geocode(query: str, limit: int = 5) -> dict:
    """
    Convert an address/place name to coordinates.

    Args:
        query: Address or place name (e.g., "1600 Pennsylvania Ave, Washington DC")
        limit: Max results
    """
    logger.info("Nominatim geocode", query=query[:50])

    with httpx.Client(timeout=15.0) as client:
        resp = client.get(
            f"{BASE_URL}/search",
            params={"q": query, "format": "json", "limit": limit, "addressdetails": 1},
            headers=HEADERS,
        )
        resp.raise_for_status()

    results = resp.json()
    return {
        "query": query,
        "results": [
            {
                "display_name": r.get("display_name"),
                "lat": float(r.get("lat", 0)),
                "lon": float(r.get("lon", 0)),
                "type": r.get("type"),
                "importance": r.get("importance"),
                "address": r.get("address", {}),
            }
            for r in results
        ],
    }


def reverse_geocode(lat: float, lon: float) -> dict:
    """
    Convert coordinates to a human-readable address.

    Args:
        lat: Latitude
        lon: Longitude
    """
    logger.info("Nominatim reverse geocode", lat=lat, lon=lon)

    with httpx.Client(timeout=15.0) as client:
        resp = client.get(
            f"{BASE_URL}/reverse",
            params={"lat": lat, "lon": lon, "format": "json", "addressdetails": 1},
            headers=HEADERS,
        )
        resp.raise_for_status()

    data = resp.json()
    return {
        "lat": lat,
        "lon": lon,
        "display_name": data.get("display_name"),
        "address": data.get("address", {}),
        "type": data.get("type"),
    }


TOOLS = {
    "geocode": {
        "function": geocode,
        "description": "Convert address/place name to coordinates via OpenStreetMap (free, no key).",
    },
    "reverse_geocode": {
        "function": reverse_geocode,
        "description": "Convert coordinates to human-readable address (free, no key).",
    },
}
