"""
SunCalc — Shadow Chronolocation.
Calculates solar azimuth/altitude for any coordinates + timestamp.
No API key required — uses mathematical models.
"""
from __future__ import annotations

import math
from datetime import datetime, timezone
import structlog

logger = structlog.get_logger()

# ── Astronomical Constants ──
RAD = math.pi / 180
DAY_MS = 86400000
J0 = 0.0009
J1970 = 2440588
J2000 = 2451545
E = RAD * 23.4397  # Obliquity of the ecliptic


def _to_julian(date: datetime) -> float:
    return date.timestamp() * 1000 / DAY_MS - 0.5 + J1970


def _from_julian(j: float) -> datetime:
    ts = (j + 0.5 - J1970) * DAY_MS / 1000
    return datetime.fromtimestamp(ts, tz=timezone.utc)


def _to_days(date: datetime) -> float:
    return _to_julian(date) - J2000


def _solar_mean_anomaly(d: float) -> float:
    return RAD * (357.5291 + 0.98560028 * d)


def _ecliptic_longitude(m: float) -> float:
    c = RAD * (1.9148 * math.sin(m) + 0.02 * math.sin(2 * m) + 0.0003 * math.sin(3 * m))
    p = RAD * 102.9372  # Perihelion of Earth
    return m + c + p + math.pi


def _declination(l: float) -> float:
    return math.asin(math.sin(0) * math.cos(E) + math.cos(0) * math.sin(E) * math.sin(l))


def _right_ascension(l: float) -> float:
    return math.atan2(math.sin(l) * math.cos(E), math.cos(l))


def _sidereal_time(d: float, lw: float) -> float:
    return RAD * (280.16 + 360.9856235 * d) - lw


def _altitude(h: float, phi: float, dec: float) -> float:
    return math.asin(math.sin(phi) * math.sin(dec) + math.cos(phi) * math.cos(dec) * math.cos(h))


def _azimuth(h: float, phi: float, dec: float) -> float:
    return math.atan2(math.sin(h), math.cos(h) * math.sin(phi) - math.tan(dec) * math.cos(phi))


def get_sun_position(lat: float, lng: float, date: str | datetime | None = None) -> dict:
    """
    Calculate the sun's position (altitude and azimuth) for given coordinates and time.

    Args:
        lat: Latitude in degrees
        lng: Longitude in degrees
        date: ISO datetime string or datetime object (defaults to now UTC)

    Returns:
        altitude: Sun's height above horizon in degrees (-90 to 90)
        azimuth: Sun's compass bearing in degrees (0=North, 90=East, 180=South, 270=West)
    """
    if date is None:
        dt = datetime.now(timezone.utc)
    elif isinstance(date, str):
        dt = datetime.fromisoformat(date.replace("Z", "+00:00"))
    else:
        dt = date

    lw = RAD * -lng
    phi = RAD * lat
    d = _to_days(dt)

    m = _solar_mean_anomaly(d)
    l = _ecliptic_longitude(m)
    dec = _declination(l)
    ra = _right_ascension(l)
    h = _sidereal_time(d, lw) - ra

    altitude_rad = _altitude(h, phi, dec)
    azimuth_rad = _azimuth(h, phi, dec)

    return {
        "latitude": lat,
        "longitude": lng,
        "datetime": dt.isoformat(),
        "altitude_degrees": round(altitude_rad / RAD, 4),
        "azimuth_degrees": round((azimuth_rad / RAD + 180) % 360, 4),
        "altitude_radians": round(altitude_rad, 6),
        "azimuth_radians": round(azimuth_rad, 6),
        "is_daytime": altitude_rad > 0,
    }


def calculate_shadow_length(
    object_height: float, lat: float, lng: float, date: str | None = None
) -> dict:
    """
    Calculate the expected shadow length of an object at a given location and time.
    Used for chronolocation — matching observed shadow lengths to sun position.

    Args:
        object_height: Height of the object casting the shadow (in meters)
        lat: Latitude
        lng: Longitude
        date: ISO datetime string (defaults to now)
    """
    sun = get_sun_position(lat, lng, date)
    altitude_rad = sun["altitude_radians"]

    if altitude_rad <= 0:
        return {**sun, "shadow_length": float("inf"), "note": "Sun below horizon — no shadow"}

    shadow_length = object_height / math.tan(altitude_rad)

    return {
        **sun,
        "object_height_m": object_height,
        "shadow_length_m": round(shadow_length, 2),
        "shadow_direction_degrees": round((sun["azimuth_degrees"] + 180) % 360, 2),
    }


def find_time_for_shadow(
    object_height: float,
    shadow_length: float,
    lat: float,
    lng: float,
    date: str | None = None,
) -> dict:
    """
    Reverse chronolocation: given object height and shadow length,
    find the time(s) of day when this shadow could occur.

    Args:
        object_height: Known height of the object (meters)
        shadow_length: Observed shadow length (meters)
        lat: Latitude
        lng: Longitude
        date: Date to check (YYYY-MM-DD format, defaults to today)
    """
    logger.info("SunCalc reverse chronolocation", lat=lat, lng=lng)

    if date:
        base_date = datetime.fromisoformat(date + "T00:00:00+00:00")
    else:
        base_date = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0)

    target_altitude = math.atan(object_height / shadow_length) / RAD
    matches = []

    # Check every 5 minutes throughout the day
    for minutes in range(0, 1440, 5):
        check_time = base_date.replace(hour=minutes // 60, minute=minutes % 60)
        sun = get_sun_position(lat, lng, check_time)
        if abs(sun["altitude_degrees"] - target_altitude) < 1.0:  # Within 1 degree
            matches.append({
                "time": check_time.strftime("%H:%M UTC"),
                "sun_altitude": sun["altitude_degrees"],
                "azimuth": sun["azimuth_degrees"],
                "error_degrees": round(abs(sun["altitude_degrees"] - target_altitude), 2),
            })

    return {
        "target_altitude_degrees": round(target_altitude, 2),
        "object_height_m": object_height,
        "shadow_length_m": shadow_length,
        "location": {"lat": lat, "lng": lng},
        "date": base_date.strftime("%Y-%m-%d"),
        "matching_times": matches,
    }


TOOLS = {
    "sun_position": {
        "function": get_sun_position,
        "description": "Calculate sun altitude and azimuth for any coordinates and time.",
    },
    "shadow_length": {
        "function": calculate_shadow_length,
        "description": "Calculate expected shadow length for chronolocation verification.",
    },
    "reverse_chronolocation": {
        "function": find_time_for_shadow,
        "description": "Given shadow length + object height, find matching time(s) of day.",
    },
}
