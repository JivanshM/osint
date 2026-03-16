"""
ExifTool — File Metadata Extraction.
Extracts EXIF, GPS, camera info, author, software, timestamps from images/documents.
Install: Download from https://exiftool.org/ and add to PATH.
On Windows: rename exiftool(-k).exe to exiftool.exe
FREE — no API key needed.
"""
from __future__ import annotations

import json
import subprocess
import structlog

logger = structlog.get_logger()


def extract_metadata(file_path: str, timeout: int = 30) -> dict:
    """
    Extract all metadata from a file (image, PDF, document, etc.).

    Args:
        file_path: Path to the file to analyze
        timeout: Max seconds to wait
    """
    logger.info("ExifTool metadata extraction", file=file_path)

    try:
        result = subprocess.run(
            ["exiftool", "-json", "-n", "-G", file_path],
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
        )

        if result.returncode != 0 and not result.stdout:
            return {
                "file": file_path,
                "error": result.stderr.strip() or "ExifTool failed",
                "metadata": {},
            }

        data = json.loads(result.stdout)
        metadata = data[0] if data else {}

        # Organize by category
        categorized = {
            "file_info": {},
            "camera": {},
            "image": {},
            "gps": {},
            "author": {},
            "dates": {},
            "other": {},
        }

        for key, value in metadata.items():
            key_lower = key.lower()
            if any(k in key_lower for k in ["filename", "filesize", "filetype", "mimetype", "directory"]):
                categorized["file_info"][key] = value
            elif any(k in key_lower for k in ["make", "model", "lens", "focal", "aperture", "shutter", "iso", "flash"]):
                categorized["camera"][key] = value
            elif any(k in key_lower for k in ["width", "height", "resolution", "colorspace", "bitdepth"]):
                categorized["image"][key] = value
            elif any(k in key_lower for k in ["gps", "latitude", "longitude", "altitude"]):
                categorized["gps"][key] = value
            elif any(k in key_lower for k in ["author", "creator", "artist", "copyright", "software"]):
                categorized["author"][key] = value
            elif any(k in key_lower for k in ["date", "time", "created", "modified"]):
                categorized["dates"][key] = value
            else:
                categorized["other"][key] = value

        # Remove empty categories
        categorized = {k: v for k, v in categorized.items() if v}

        return {
            "file": file_path,
            "total_fields": len(metadata),
            "has_gps": bool(categorized.get("gps")),
            "metadata": categorized,
            "raw": metadata,
        }

    except FileNotFoundError:
        logger.warning("ExifTool not installed")
        return {
            "file": file_path,
            "error": "exiftool not installed. Download from https://exiftool.org/ and add to PATH.",
            "metadata": {},
        }
    except json.JSONDecodeError:
        return {"file": file_path, "error": "Failed to parse exiftool output", "metadata": {}}
    except subprocess.TimeoutExpired:
        return {"file": file_path, "error": f"ExifTool timed out after {timeout}s", "metadata": {}}
    except Exception as e:
        return {"file": file_path, "error": str(e), "metadata": {}}


def extract_gps(file_path: str, timeout: int = 15) -> dict:
    """
    Extract GPS coordinates from an image file.

    Args:
        file_path: Path to the image file
        timeout: Max seconds to wait
    """
    logger.info("ExifTool GPS extraction", file=file_path)

    try:
        result = subprocess.run(
            ["exiftool", "-json", "-n", "-GPS*", "-GPSPosition", file_path],
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
        )

        if result.returncode != 0 and not result.stdout:
            return {"file": file_path, "has_gps": False, "error": result.stderr.strip()}

        data = json.loads(result.stdout)
        gps_data = data[0] if data else {}

        lat = gps_data.get("GPSLatitude") or gps_data.get("EXIF:GPSLatitude")
        lng = gps_data.get("GPSLongitude") or gps_data.get("EXIF:GPSLongitude")

        if lat is not None and lng is not None:
            return {
                "file": file_path,
                "has_gps": True,
                "latitude": float(lat),
                "longitude": float(lng),
                "altitude": gps_data.get("GPSAltitude"),
                "google_maps_url": f"https://www.google.com/maps?q={lat},{lng}",
                "raw_gps": gps_data,
            }

        return {"file": file_path, "has_gps": False, "message": "No GPS data found in file"}

    except FileNotFoundError:
        return {
            "file": file_path,
            "has_gps": False,
            "error": "exiftool not installed. Download from https://exiftool.org/",
        }
    except Exception as e:
        return {"file": file_path, "has_gps": False, "error": str(e)}


TOOLS = {
    "metadata": {
        "function": extract_metadata,
        "description": "Extract all metadata (EXIF, camera, author, dates) from images/documents using ExifTool (free).",
    },
    "gps": {
        "function": extract_gps,
        "description": "Extract GPS coordinates from an image file using ExifTool (free).",
    },
}
