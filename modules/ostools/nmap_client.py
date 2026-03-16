"""
Port Scanner — Network port scanning & service detection.
Uses nmap CLI if available, falls back to pure Python socket scanner.
FREE — no API key needed.
"""
from __future__ import annotations

import subprocess
import socket
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
import structlog

logger = structlog.get_logger()

# Common service names by port
COMMON_SERVICES = {
    21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "dns",
    80: "http", 110: "pop3", 111: "rpcbind", 135: "msrpc",
    139: "netbios-ssn", 143: "imap", 443: "https", 445: "microsoft-ds",
    993: "imaps", 995: "pop3s", 1433: "ms-sql", 1521: "oracle",
    2222: "ssh", 3306: "mysql", 3389: "ms-wbt-server", 5432: "postgresql",
    5900: "vnc", 6379: "redis", 8000: "http-alt", 8080: "http-proxy",
    8443: "https-alt", 8888: "http-alt", 9090: "zeus-admin",
    27017: "mongodb", 6667: "irc", 1883: "mqtt", 5000: "http-alt",
}

# Top 100 common ports for quick scan
TOP_100_PORTS = [
    21, 22, 23, 25, 53, 80, 110, 111, 135, 139, 143, 443, 445, 993, 995,
    1433, 1521, 2049, 2222, 3306, 3389, 5432, 5900, 5985, 6379, 6667,
    8000, 8080, 8443, 8888, 9090, 9200, 9999, 10000, 27017, 1883, 5000,
    4443, 7070, 8081, 8082, 8083, 8084, 8085, 8086, 8087, 8088, 8089,
    1080, 1099, 1234, 1337, 2000, 2001, 2222, 3000, 3001, 4000, 4444,
    4567, 5001, 5555, 5601, 6000, 6001, 7000, 7001, 7777, 8001, 8002,
    8008, 8090, 8181, 8282, 8383, 8484, 8585, 8686, 8787, 8989, 9000,
    9001, 9002, 9191, 9292, 9393, 9494, 9595, 9696, 9797, 9898,
    1025, 1026, 1027, 1028, 1029, 49152, 49153, 49154,
]

# Top 1000 = top 100 + range-based
TOP_1000_PORTS = sorted(set(TOP_100_PORTS + list(range(1, 1025))))


def _grab_banner(host: str, port: int, timeout: float = 3) -> str:
    """Try to grab a service banner."""
    try:
        with socket.create_connection((host, port), timeout=timeout) as s:
            s.settimeout(timeout)
            # Send HTTP probe for web ports
            if port in (80, 8080, 8000, 8443, 443, 8888, 3000, 5000, 8081, 9090):
                s.send(b"HEAD / HTTP/1.0\r\nHost: probe\r\n\r\n")
            banner = s.recv(1024).decode("utf-8", errors="ignore").strip()
            return banner[:200]
    except Exception:
        return ""


def _python_scan(target: str, ports: list[int], timeout: int = 90) -> dict:
    """Pure Python socket-based port scanner."""
    logger.info("Python port scan", target=target, port_count=len(ports))
    open_ports = []

    def check_port(port: int) -> dict | None:
        try:
            with socket.create_connection((target, port), timeout=2) as s:
                service = COMMON_SERVICES.get(port, "unknown")
                banner = _grab_banner(target, port)
                product = ""
                version = ""
                if banner:
                    # Try to extract server info from banner
                    if "SSH" in banner:
                        service = "ssh"
                        parts = banner.split()
                        if parts:
                            product = parts[0]
                            if len(parts) > 1:
                                version = parts[1]
                    elif "HTTP" in banner:
                        service = "http" if port != 443 else "https"
                        for line in banner.split("\n"):
                            if line.lower().startswith("server:"):
                                product = line.split(":", 1)[1].strip()
                    elif "FTP" in banner.upper():
                        service = "ftp"
                        product = banner
                    elif "SMTP" in banner.upper():
                        service = "smtp"
                        product = banner
                return {
                    "port": port,
                    "protocol": "tcp",
                    "state": "open",
                    "service": service,
                    "product": product,
                    "version": version,
                    "banner": banner,
                }
        except (socket.timeout, ConnectionRefusedError, OSError):
            return None

    with ThreadPoolExecutor(max_workers=50) as executor:
        futures = {executor.submit(check_port, port): port for port in ports}
        for future in as_completed(futures, timeout=timeout):
            try:
                result = future.result()
                if result:
                    open_ports.append(result)
                    logger.info("Open port found", port=result["port"],
                              service=result["service"])
            except Exception:
                pass

    open_ports.sort(key=lambda x: x["port"])

    return {
        "target": target,
        "scan_type": "python_socket",
        "open_port_count": len(open_ports),
        "open_ports": open_ports,
        "hosts": [{"ip": target, "open_ports": open_ports}],
    }


def scan_ports(
    target: str,
    ports: str = "",
    scan_type: str = "top1000",
    timeout: int = 120,
) -> dict:
    """
    Scan a target for open ports and services.

    Args:
        target: IP address or hostname to scan
        ports: Specific ports (e.g. "22,80,443" or "1-1000"). Empty = top 1000.
        scan_type: "top1000", "quick" (top 100), or "full" (all 65535)
        timeout: Max seconds to wait for scan to complete
    """
    logger.info("Port scan", target=target, scan_type=scan_type)

    # Try nmap first
    try:
        cmd = ["nmap", "-sV", "-T4", "-oX", "-"]
        if ports:
            cmd.extend(["-p", ports])
        elif scan_type == "quick":
            cmd.extend(["--top-ports", "100"])
        elif scan_type == "full":
            cmd.extend(["-p-"])
        else:
            cmd.extend(["--top-ports", "1000"])
        cmd.append(target)

        result = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=timeout, shell=False)

        if result.returncode != 0 and not result.stdout:
            raise FileNotFoundError("nmap failed")

        root = ET.fromstring(result.stdout)
        hosts = []
        for host_el in root.findall(".//host"):
            status = host_el.find("status")
            if status is not None and status.get("state") != "up":
                continue
            addr_el = host_el.find("address")
            ip = addr_el.get("addr", target) if addr_el is not None else target
            open_ports = []
            for port_el in host_el.findall(".//port"):
                state_el = port_el.find("state")
                if state_el is not None and state_el.get("state") == "open":
                    service_el = port_el.find("service")
                    open_ports.append({
                        "port": int(port_el.get("portid", 0)),
                        "protocol": port_el.get("protocol", "tcp"),
                        "state": "open",
                        "service": service_el.get("name", "unknown") if service_el is not None else "unknown",
                        "product": service_el.get("product", "") if service_el is not None else "",
                        "version": service_el.get("version", "") if service_el is not None else "",
                    })
            hosts.append({"ip": ip, "open_ports": open_ports})

        all_ports = [p for h in hosts for p in h["open_ports"]]
        return {
            "target": target, "scan_type": scan_type,
            "open_port_count": len(all_ports), "open_ports": all_ports,
            "hosts": hosts,
        }

    except (FileNotFoundError, ET.ParseError, subprocess.TimeoutExpired):
        logger.info("nmap not available, using Python socket scanner")

    # Fallback: Python socket scanner
    if ports:
        # Parse port specification
        port_list = []
        for part in ports.split(","):
            part = part.strip()
            if "-" in part:
                start, end = part.split("-", 1)
                port_list.extend(range(int(start), int(end) + 1))
            else:
                port_list.append(int(part))
    elif scan_type == "quick":
        port_list = TOP_100_PORTS
    elif scan_type == "full":
        port_list = list(range(1, 65536))
    else:
        port_list = TOP_1000_PORTS

    return _python_scan(target, port_list, timeout=timeout)


TOOLS = {
    "scan": {
        "function": scan_ports,
        "description": "Scan ports and detect services on IP/hostname. Uses nmap if installed, otherwise Python sockets.",
    },
}
