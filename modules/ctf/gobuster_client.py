"""
Directory & File Bruteforcing — Discover hidden paths on web servers.
Uses gobuster CLI if available, falls back to pure Python requests-based scanner.
FREE — no API key needed.
"""
from __future__ import annotations

import subprocess
import structlog
import httpx
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = structlog.get_logger()

# Common directories to check when no wordlist is provided
DEFAULT_WORDLIST = [
    "", "index.html", "index.php", "admin", "login", "dashboard",
    "wp-admin", "wp-login.php", "wp-content", "wp-includes",
    "administrator", "phpmyadmin", "robots.txt", "sitemap.xml",
    ".git", ".env", ".htaccess", ".htpasswd", "backup", "backups",
    "config", "config.php", "db", "database", "debug", "dev",
    "docs", "flag", "flag.txt", "flags", "hidden", "secret",
    "secrets", "server-status", "shell", "test", "tmp", "upload",
    "uploads", "api", "api/v1", "cgi-bin", "bin", "console",
    "panel", "portal", "manager", "user", "users", "home",
    "assets", "static", "css", "js", "images", "img", "files",
    "private", "public", "internal", "old", "new", "temp",
    "log", "logs", "error", "errors", "info", "status",
    "readme", "README.md", "LICENSE", "CHANGELOG", "notes.txt",
    "passwords.txt", "credentials", "id_rsa", ".ssh",
    "xmlrpc.php", "server-info", "info.php", "phpinfo.php",
    "wp-json", "rest", "graphql", "swagger", "api-docs",
    "actuator", "health", "metrics", "env", "trace",
    ".git/HEAD", ".git/config", ".svn/entries", ".DS_Store",
    "composer.json", "package.json", "Gruntfile.js",
    "Dockerfile", "docker-compose.yml", ".dockerenv",
    "Makefile", "Rakefile", "Gemfile",
]


def _python_dirbust(target_url: str, paths: list[str], extensions: list[str],
                     threads: int = 10, timeout: int = 10) -> dict:
    """Pure Python directory bruteforce using httpx."""
    base = target_url.rstrip("/")
    found = []
    checked = 0
    errors = 0

    urls_to_check = []
    for path in paths:
        urls_to_check.append(f"{base}/{path}")
        for ext in extensions:
            urls_to_check.append(f"{base}/{path}.{ext}")

    def check_url(url: str) -> dict | None:
        try:
            with httpx.Client(timeout=timeout, follow_redirects=False, verify=False) as client:
                resp = client.get(url)
                if resp.status_code not in (404, 403, 405, 500, 502, 503):
                    return {
                        "url": url,
                        "status": resp.status_code,
                        "size": len(resp.content),
                        "content_type": resp.headers.get("content-type", ""),
                    }
        except Exception:
            pass
        return None

    with ThreadPoolExecutor(max_workers=threads) as executor:
        futures = {executor.submit(check_url, url): url for url in urls_to_check}
        for future in as_completed(futures):
            checked += 1
            result = future.result()
            if result:
                found.append(result)
                logger.info("Found path", url=result["url"], status=result["status"])

    return {
        "target": target_url,
        "paths_found": found,
        "total_checked": checked,
        "total_found": len(found),
        "method": "python_requests",
    }


def dirbust(
    target_url: str,
    wordlist: str = "",
    extensions: str = "php,html,txt,bak,old,zip",
    threads: int = 10,
    timeout: int = 120,
) -> dict:
    """
    Bruteforce directories and files on a web server.

    Args:
        target_url: Target URL (e.g., "http://10.10.10.1")
        wordlist: Path to wordlist file (uses built-in list if empty)
        extensions: Comma-separated file extensions to check
        threads: Number of concurrent threads
        timeout: Max seconds to wait
    """
    logger.info("Directory bruteforce", target=target_url)

    ext_list = [e.strip() for e in extensions.split(",") if e.strip()]

    # Try gobuster first
    if wordlist:
        try:
            cmd = [
                "gobuster", "dir",
                "-u", target_url,
                "-w", wordlist,
                "-x", extensions,
                "-t", str(threads),
                "-q", "--no-error",
                "-o", "-",
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            if result.returncode == 0 and result.stdout.strip():
                found = []
                for line in result.stdout.strip().split("\n"):
                    line = line.strip()
                    if line and "Status:" in line:
                        parts = line.split()
                        if len(parts) >= 3:
                            found.append({
                                "url": parts[0],
                                "status": int(parts[1].replace("(Status:", "").replace(")", "")),
                                "size": parts[-1] if "Size:" in line else "",
                            })
                return {
                    "target": target_url,
                    "paths_found": found,
                    "total_found": len(found),
                    "method": "gobuster",
                }
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass

    # Fallback: Python-based bruteforce
    paths = DEFAULT_WORDLIST
    if wordlist:
        try:
            with open(wordlist) as f:
                paths = [line.strip() for line in f if line.strip() and not line.startswith("#")]
        except Exception:
            pass

    return _python_dirbust(target_url, paths, ext_list, threads=threads)


TOOLS = {
    "dirbust": {
        "function": dirbust,
        "description": "Bruteforce hidden directories and files on a web server. Uses gobuster or Python fallback.",
    },
}
