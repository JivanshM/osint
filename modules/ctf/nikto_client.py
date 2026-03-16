"""
Web Vulnerability Scanner — Detect common web vulnerabilities.
Uses nikto CLI if available, falls back to pure Python checks.
FREE — no API key needed.
"""
from __future__ import annotations

import subprocess
import structlog
import httpx

logger = structlog.get_logger()

# Common vulnerability checks (pure Python fallback)
VULN_CHECKS = [
    # (path, description, severity)
    ("/.git/HEAD", "Git repository exposed", "HIGH"),
    ("/.git/config", "Git config exposed", "HIGH"),
    ("/.env", "Environment file exposed (may contain secrets)", "CRITICAL"),
    ("/.htpasswd", "Password file exposed", "CRITICAL"),
    ("/.htaccess", "Apache config exposed", "MEDIUM"),
    ("/robots.txt", "Robots.txt (may reveal hidden paths)", "INFO"),
    ("/sitemap.xml", "Sitemap found", "INFO"),
    ("/phpinfo.php", "PHP info page exposed", "HIGH"),
    ("/info.php", "PHP info page exposed", "HIGH"),
    ("/server-status", "Apache server-status exposed", "HIGH"),
    ("/server-info", "Apache server-info exposed", "HIGH"),
    ("/wp-login.php", "WordPress login page", "INFO"),
    ("/wp-admin/", "WordPress admin panel", "INFO"),
    ("/administrator/", "Joomla admin panel", "INFO"),
    ("/phpmyadmin/", "phpMyAdmin panel exposed", "HIGH"),
    ("/adminer.php", "Adminer database tool exposed", "HIGH"),
    ("/wp-config.php.bak", "WordPress config backup", "CRITICAL"),
    ("/config.php.bak", "Config file backup", "CRITICAL"),
    ("/backup.sql", "SQL backup file exposed", "CRITICAL"),
    ("/backup.zip", "Backup archive exposed", "CRITICAL"),
    ("/dump.sql", "SQL dump file exposed", "CRITICAL"),
    ("/db.sql", "Database dump exposed", "CRITICAL"),
    ("/debug", "Debug endpoint exposed", "MEDIUM"),
    ("/console", "Interactive console exposed", "CRITICAL"),
    ("/shell", "Shell endpoint detected", "CRITICAL"),
    ("/api/", "API endpoint found", "INFO"),
    ("/api/v1/", "API v1 endpoint found", "INFO"),
    ("/swagger/", "Swagger API docs exposed", "MEDIUM"),
    ("/api-docs/", "API documentation exposed", "MEDIUM"),
    ("/graphql", "GraphQL endpoint found", "MEDIUM"),
    ("/xmlrpc.php", "XML-RPC enabled (potential attack vector)", "MEDIUM"),
    ("/cgi-bin/", "CGI-BIN directory found", "MEDIUM"),
    ("/.svn/entries", "SVN repository exposed", "HIGH"),
    ("/.DS_Store", "macOS file listing exposed", "MEDIUM"),
    ("/composer.json", "PHP dependencies exposed", "LOW"),
    ("/package.json", "Node.js dependencies exposed", "LOW"),
    ("/Dockerfile", "Docker configuration exposed", "MEDIUM"),
    ("/.dockerenv", "Running inside Docker", "INFO"),
    ("/id_rsa", "SSH private key exposed", "CRITICAL"),
    ("/.ssh/id_rsa", "SSH private key exposed", "CRITICAL"),
    ("/flag.txt", "CTF flag file!", "CRITICAL"),
    ("/flag", "CTF flag endpoint!", "CRITICAL"),
    ("/secret.txt", "Secret file exposed", "HIGH"),
    ("/passwords.txt", "Password file exposed", "CRITICAL"),
    ("/credentials.txt", "Credentials file exposed", "CRITICAL"),
]


def scan_vulns(target_url: str, port: int = 0, timeout: int = 120) -> dict:
    """
    Scan a web server for common vulnerabilities.

    Args:
        target_url: Target URL (e.g., "http://10.10.10.1")
        port: Target port (0 = auto-detect from URL)
        timeout: Max seconds to wait
    """
    logger.info("Vulnerability scan", target=target_url)

    base = target_url.rstrip("/")

    # Try nikto first
    try:
        cmd = ["nikto", "-h", target_url, "-Format", "csv", "-output", "-", "-Tuning", "x6b"]
        if port:
            cmd.extend(["-port", str(port)])
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if result.returncode == 0 and result.stdout.strip():
            vulns = []
            for line in result.stdout.strip().split("\n"):
                if line.startswith('"'):
                    parts = line.strip('"').split('","')
                    if len(parts) >= 4:
                        vulns.append({
                            "url": parts[1] if len(parts) > 1 else "",
                            "method": parts[2] if len(parts) > 2 else "",
                            "description": parts[3] if len(parts) > 3 else "",
                            "severity": "MEDIUM",
                        })
            return {
                "target": target_url,
                "vulnerabilities": vulns,
                "total_found": len(vulns),
                "method": "nikto",
            }
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # Fallback: Python-based vulnerability checks
    vulns = []
    headers_info = {}

    # Check security headers
    try:
        with httpx.Client(timeout=15, follow_redirects=True, verify=False) as client:
            resp = client.get(base)
            headers = dict(resp.headers)
            headers_info = {
                "server": headers.get("server", "Unknown"),
                "x-powered-by": headers.get("x-powered-by", ""),
                "content-type": headers.get("content-type", ""),
            }

            # Check missing security headers
            security_headers = {
                "X-Frame-Options": "Missing X-Frame-Options (clickjacking risk)",
                "X-Content-Type-Options": "Missing X-Content-Type-Options (MIME sniffing risk)",
                "Strict-Transport-Security": "Missing HSTS header",
                "Content-Security-Policy": "Missing Content-Security-Policy",
                "X-XSS-Protection": "Missing X-XSS-Protection",
            }
            for header, desc in security_headers.items():
                if header.lower() not in {k.lower() for k in headers}:
                    vulns.append({
                        "url": base,
                        "description": desc,
                        "severity": "LOW",
                    })

            # Server version disclosure
            server = headers.get("server", "")
            if server and ("/" in server or any(c.isdigit() for c in server)):
                vulns.append({
                    "url": base,
                    "description": f"Server version disclosed: {server}",
                    "severity": "LOW",
                })

            x_powered = headers.get("x-powered-by", "")
            if x_powered:
                vulns.append({
                    "url": base,
                    "description": f"X-Powered-By disclosed: {x_powered}",
                    "severity": "LOW",
                })
    except Exception as e:
        logger.warning("Failed to check main page", error=str(e))

    # Check for common vulnerable paths
    for path, desc, severity in VULN_CHECKS:
        try:
            with httpx.Client(timeout=8, follow_redirects=False, verify=False) as client:
                resp = client.get(f"{base}{path}")
                if resp.status_code == 200:
                    body_preview = resp.text[:200]
                    vulns.append({
                        "url": f"{base}{path}",
                        "description": desc,
                        "severity": severity,
                        "status_code": resp.status_code,
                        "content_preview": body_preview,
                    })
                    logger.info("Vulnerability found", path=path, desc=desc)
        except Exception:
            continue

    return {
        "target": target_url,
        "server_info": headers_info,
        "vulnerabilities": vulns,
        "total_found": len(vulns),
        "method": "python_scanner",
    }


TOOLS = {
    "scan": {
        "function": scan_vulns,
        "description": "Scan web server for common vulnerabilities (exposed files, missing headers, etc.).",
    },
}
