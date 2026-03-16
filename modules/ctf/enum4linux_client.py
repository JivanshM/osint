"""
SMB Enumeration — Discover shares, users, and info via SMB.
Uses enum4linux CLI if available, falls back to Python smbclient.
FREE — no API key needed.
"""
from __future__ import annotations

import subprocess
import re
import structlog

logger = structlog.get_logger()


def enumerate_smb(target: str, timeout: int = 60) -> dict:
    """
    Enumerate SMB shares, users, and system info.

    Args:
        target: Target IP address
        timeout: Max seconds to wait
    """
    logger.info("SMB enumeration", target=target)

    # Try enum4linux
    try:
        cmd = ["enum4linux", "-a", target]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if result.stdout.strip():
            return _parse_enum4linux(target, result.stdout)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # Try enum4linux-ng (Python version)
    try:
        cmd = ["enum4linux-ng", "-A", target]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if result.stdout.strip():
            return _parse_enum4linux(target, result.stdout)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # Python fallback using smbclient
    try:
        from smb.SMBConnection import SMBConnection
        conn = SMBConnection("", "", "scanner", target)
        connected = conn.connect(target, 445, timeout=10)
        if connected:
            shares = conn.listShares()
            share_list = []
            for share in shares:
                share_info = {
                    "name": share.name,
                    "type": str(share.type),
                    "comments": share.comments,
                }
                # Try to list files in each share
                try:
                    files = conn.listPath(share.name, "/")
                    share_info["files"] = [f.filename for f in files[:20]]
                except Exception:
                    share_info["files"] = []
                share_list.append(share_info)
            conn.close()
            return {
                "target": target,
                "shares": share_list,
                "total_shares": len(share_list),
                "method": "pysmb",
            }
    except ImportError:
        pass
    except Exception as e:
        logger.warning("pysmb failed", error=str(e))

    # Last resort: try smbclient CLI
    try:
        cmd = ["smbclient", "-L", target, "-N"]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.stdout:
            shares = re.findall(r"^\s+(\S+)\s+Disk", result.stdout, re.MULTILINE)
            return {
                "target": target,
                "shares": [{"name": s} for s in shares],
                "total_shares": len(shares),
                "raw_output": result.stdout[:2000],
                "method": "smbclient",
            }
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    return {
        "target": target,
        "shares": [],
        "total_shares": 0,
        "error": "No SMB enumeration tools available (enum4linux, pysmb, smbclient).",
        "method": "none",
    }


def _parse_enum4linux(target: str, output: str) -> dict:
    """Parse enum4linux output."""
    shares = re.findall(r"^\s*(\S+)\s+Disk\s+(.*?)$", output, re.MULTILINE)
    users = re.findall(r"user:\[(\S+?)\]", output)
    groups = re.findall(r"group:\[(\S+?)\]", output)
    os_info = re.findall(r"OS=\[(.*?)\]", output)
    workgroup = re.findall(r"Workgroup=\[(.*?)\]", output)

    return {
        "target": target,
        "shares": [{"name": s[0], "comment": s[1].strip()} for s in shares],
        "total_shares": len(shares),
        "users": list(set(users)),
        "groups": list(set(groups)),
        "os_info": os_info[0] if os_info else "",
        "workgroup": workgroup[0] if workgroup else "",
        "raw_length": len(output),
        "method": "enum4linux",
    }


TOOLS = {
    "enumerate": {
        "function": enumerate_smb,
        "description": "Enumerate SMB shares, users, and system info on a target.",
    },
}
