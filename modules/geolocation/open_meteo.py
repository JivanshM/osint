"""
Open-Meteo — Historical Weather Verification.
Free API, no key required. ECMWF IFS dataset at 9km resolution.
Data back to 1940.
"""
from __future__ import annotations

import httpx
import structlog

logger = structlog.get_logger()

BASE_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


def get_historical_weather(
    lat: float,
    lng: float,
    start_date: str,
    end_date: str,
    hourly_vars: list[str] | None = None,
) -> dict:
    """
    Get historical weather data for verification of media claims.

    Args:
        lat: Latitude
        lng: Longitude
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
        hourly_vars: Weather variables to retrieve. Options include:
            temperature_2m, relative_humidity_2m, precipitation, snowfall,
            cloud_cover, wind_speed_10m, wind_direction_10m, soil_moisture_0_to_7cm,
            visibility, weather_code
    """
    logger.info("Open-Meteo historical", lat=lat, lng=lng, dates=f"{start_date} to {end_date}")

    if hourly_vars is None:
        hourly_vars = [
            "temperature_2m",
            "relative_humidity_2m",
            "precipitation",
            "cloud_cover",
            "wind_speed_10m",
            "visibility",
            "weather_code",
        ]

    with httpx.Client(timeout=30.0) as client:
        resp = client.get(
            BASE_URL,
            params={
                "latitude": lat,
                "longitude": lng,
                "start_date": start_date,
                "end_date": end_date,
                "hourly": ",".join(hourly_vars),
                "timezone": "UTC",
            },
        )
        resp.raise_for_status()

    data = resp.json()
    hourly = data.get("hourly", {})

    return {
        "location": {"lat": lat, "lng": lng},
        "elevation": data.get("elevation"),
        "timezone": data.get("timezone"),
        "period": f"{start_date} to {end_date}",
        "hourly_data": {
            "time": hourly.get("time", []),
            **{var: hourly.get(var, []) for var in hourly_vars},
        },
        "units": data.get("hourly_units", {}),
    }


def verify_weather_claim(
    lat: float,
    lng: float,
    date: str,
    claimed_conditions: dict,
) -> dict:
    """
    Verify if claimed weather conditions match historical records.

    Args:
        lat: Latitude
        lng: Longitude
        date: Date to verify (YYYY-MM-DD)
        claimed_conditions: Dict with optional keys:
            - temperature_c: claimed temperature in Celsius
            - precipitation: True/False whether it was raining/snowing
            - cloud_cover_pct: claimed cloud cover percentage
            - visibility_km: claimed visibility
    """
    logger.info("Open-Meteo weather verification", date=date)

    weather = get_historical_weather(lat, lng, date, date)
    hourly = weather.get("hourly_data", {})

    verification = {"date": date, "location": {"lat": lat, "lng": lng}, "checks": []}

    # Temperature check
    if "temperature_c" in claimed_conditions and "temperature_2m" in hourly:
        temps = [t for t in hourly["temperature_2m"] if t is not None]
        if temps:
            min_t, max_t = min(temps), max(temps)
            claimed_t = claimed_conditions["temperature_c"]
            match = min_t - 3 <= claimed_t <= max_t + 3
            verification["checks"].append({
                "parameter": "temperature",
                "claimed": claimed_t,
                "actual_range": f"{min_t:.1f}°C to {max_t:.1f}°C",
                "match": match,
            })

    # Precipitation check
    if "precipitation" in claimed_conditions and "precipitation" in hourly:
        precip_vals = [p for p in hourly["precipitation"] if p is not None]
        had_precip = any(p > 0.1 for p in precip_vals)
        match = had_precip == claimed_conditions["precipitation"]
        verification["checks"].append({
            "parameter": "precipitation",
            "claimed": claimed_conditions["precipitation"],
            "actual": had_precip,
            "total_mm": sum(precip_vals),
            "match": match,
        })

    # Cloud cover check
    if "cloud_cover_pct" in claimed_conditions and "cloud_cover" in hourly:
        clouds = [c for c in hourly["cloud_cover"] if c is not None]
        if clouds:
            avg_cloud = sum(clouds) / len(clouds)
            claimed_cloud = claimed_conditions["cloud_cover_pct"]
            match = abs(avg_cloud - claimed_cloud) < 30
            verification["checks"].append({
                "parameter": "cloud_cover",
                "claimed": f"{claimed_cloud}%",
                "actual_avg": f"{avg_cloud:.0f}%",
                "match": match,
            })

    all_match = all(c["match"] for c in verification["checks"]) if verification["checks"] else None
    verification["overall_match"] = all_match

    return verification


def get_current_weather(lat: float, lng: float) -> dict:
    """Get current weather conditions for a location."""
    logger.info("Open-Meteo current weather", lat=lat, lng=lng)

    with httpx.Client(timeout=15.0) as client:
        resp = client.get(
            FORECAST_URL,
            params={
                "latitude": lat,
                "longitude": lng,
                "current": "temperature_2m,relative_humidity_2m,precipitation,cloud_cover,wind_speed_10m",
                "timezone": "UTC",
            },
        )
        resp.raise_for_status()

    return resp.json().get("current", {})


TOOLS = {
    "historical_weather": {
        "function": get_historical_weather,
        "description": "Get historical weather data for any location and date range (back to 1940).",
    },
    "verify_weather": {
        "function": verify_weather_claim,
        "description": "Verify claimed weather conditions against historical ECMWF records.",
    },
    "current_weather": {
        "function": get_current_weather,
        "description": "Get current weather for a location.",
    },
}
