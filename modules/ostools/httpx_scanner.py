"""
httpx Scanner — HTTP Probing & Tech Detection (ProjectDiscovery).
NOT the Python httpx library — this is the Go-based httpx CLI tool.
Probes URLs for status codes, titles, tech stack, CDN detection, etc.
Install: Download from https://github.com/projectdiscovery/httpx/releases
FREE — no API key needed.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import structlog

logger = structlog.get_logger()


def _find_httpx_binary() -> str:
    """Find the ProjectDiscovery httpx binary (httpx-toolkit in Kali, httpx-pd in Docker, httpx otherwise)."""
    for name in ["httpx-toolkit", "httpx-pd", "httpx"]:
        if shutil.which(name):
            return name
    return "httpx"  # fallback, will raise FileNotFoundError if missing


def probe_url(url: str, timeout: int = 30) -> dict:
    """
    Probe a single URL for HTTP info, tech stack, and CDN detection.

    Args:
        url: URL to probe (e.g., "https://example.com")
        timeout: Max seconds to wait
    """
    logger.info("httpx probe", url=url)

    try:
        binary = _find_httpx_binary()
        cmd = [
            binary,
            "-u", url,
            "-json",
            "-silent",
            "-tech-detect",
            "-status-code",
            "-title",
            "-server",
            "-content-length",
            "-content-type",
            "-follow-redirects",
        ]

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
        )

        # Parse JSON output
        for line in result.stdout.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
                return {
                    "url": data.get("url", url),
                    "status_code": data.get("status_code") or data.get("status-code"),
                    "title": data.get("title", ""),
                    "server": data.get("webserver", "") or data.get("server", ""),
                    "content_type": data.get("content_type", "") or data.get("content-type", ""),
                    "content_length": data.get("content_length") or data.get("content-length"),
                    "technologies": data.get("tech", []) or data.get("technologies", []),
                    "cdn": data.get("cdn", False),
                    "cdn_name": data.get("cdn_name", ""),
                    "final_url": data.get("final_url", data.get("url", url)),
                    "host": data.get("host", ""),
                    "ip": data.get("a", []),
                    "tls": {
                        "version": data.get("tls", {}).get("version", ""),
                        "cipher": data.get("tls", {}).get("cipher", ""),
                    } if data.get("tls") else {},
                    "found": True,
                }
            except json.JSONDecodeError:
                continue

        return {
            "url": url,
            "found": False,
            "error": "No valid response from httpx",
        }

    except FileNotFoundError:
        logger.warning("httpx (ProjectDiscovery) not installed")
        return {
            "url": url,
            "found": False,
            "error": "httpx scanner not installed. Download from https://github.com/projectdiscovery/httpx/releases",
        }
    except subprocess.TimeoutExpired:
        return {"url": url, "found": False, "error": f"httpx timed out after {timeout}s"}
    except Exception as e:
        return {"url": url, "found": False, "error": str(e)}


def probe_list(urls: list[str], timeout: int = 60) -> dict:
    """
    Probe multiple URLs for HTTP info and tech detection.

    Args:
        urls: List of URLs to probe
        timeout: Max seconds to wait for all probes
    """
    logger.info("httpx batch probe", url_count=len(urls))

    try:
        # Feed URLs via stdin
        input_text = "\n".join(urls)
        binary = _find_httpx_binary()

        cmd = [
            binary,
            "-json",
            "-silent",
            "-tech-detect",
            "-status-code",
            "-title",
            "-server",
            "-follow-redirects",
        ]

        result = subprocess.run(
            cmd,
            input=input_text,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
        )

        probes = []
        for line in result.stdout.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
                probes.append({
                    "url": data.get("url", ""),
                    "status_code": data.get("status_code") or data.get("status-code"),
                    "title": data.get("title", ""),
                    "server": data.get("webserver", "") or data.get("server", ""),
                    "technologies": data.get("tech", []) or data.get("technologies", []),
                    "cdn": data.get("cdn", False),
                })
            except json.JSONDecodeError:
                continue

        return {
            "total_probed": len(probes),
            "total_input": len(urls),
            "results": probes,
        }

    except FileNotFoundError:
        return {
            "error": "httpx scanner not installed. Download from https://github.com/projectdiscovery/httpx/releases",
            "results": [],
        }
    except subprocess.TimeoutExpired:
        return {"error": f"httpx batch timed out after {timeout}s", "results": []}
    except Exception as e:
        return {"error": str(e), "results": []}


TOOLS = {
    "probe": {
        "function": probe_url,
        "description": "Probe a URL for status, title, server, tech stack, CDN using httpx scanner (free).",
    },
    "batch_probe": {
        "function": probe_list,
        "description": "Batch-probe multiple URLs for HTTP info and tech detection using httpx scanner (free).",
    },
}
