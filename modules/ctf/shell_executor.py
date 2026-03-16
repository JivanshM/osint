"""
Shell Executor — Run arbitrary commands for pentesting.
Sandboxed: blocks destructive system commands.
"""
from __future__ import annotations

import subprocess
import re
import structlog

logger = structlog.get_logger()

# Commands that are BLOCKED for safety
BLOCKED_PATTERNS = [
    r"rm\s+(-rf?|--recursive)",
    r"format\s+[a-z]:",
    r"mkfs\.",
    r"dd\s+if=",
    r":()\{.*\}",  # Fork bomb
    r"shutdown",
    r"reboot",
    r"halt",
    r"poweroff",
    r"init\s+[06]",
    r"del\s+/[sS]",
    r"rmdir\s+/[sS]",
]

# Patterns to detect CTF flags
FLAG_PATTERNS = [
    r"(?:flag|FLAG|Flag)\{[^}]+\}",
    r"(?:ctf|CTF)\{[^}]+\}",
    r"(?:key|KEY)\{[^}]+\}",
    r"(?:THM|thm)\{[^}]+\}",
    r"(?:HTB|htb)\{[^}]+\}",
    r"(?:picoCTF)\{[^}]+\}",
]


def execute(command: str, timeout: int = 60, cwd: str = "") -> dict:
    """
    Execute a shell command and return output.

    Args:
        command: Shell command to execute
        timeout: Max seconds to wait
        cwd: Working directory (optional)
    """
    logger.info("Shell execute", command=command[:100])

    # Safety check
    for pattern in BLOCKED_PATTERNS:
        if re.search(pattern, command, re.IGNORECASE):
            return {
                "command": command,
                "error": f"BLOCKED: Command matches dangerous pattern ({pattern})",
                "stdout": "",
                "stderr": "",
                "exit_code": -1,
            }

    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd or None,
        )

        stdout = result.stdout[:10000]  # Limit output
        stderr = result.stderr[:5000]
        combined = stdout + stderr

        # Check for flags
        flags_found = []
        for pattern in FLAG_PATTERNS:
            matches = re.findall(pattern, combined)
            if matches:
                flags_found.extend(matches)

        return {
            "command": command,
            "stdout": stdout,
            "stderr": stderr,
            "exit_code": result.returncode,
            "flags_found": list(set(flags_found)),
        }

    except subprocess.TimeoutExpired:
        return {
            "command": command,
            "error": f"Command timed out after {timeout}s",
            "stdout": "",
            "stderr": "",
            "exit_code": -1,
        }
    except Exception as e:
        return {
            "command": command,
            "error": str(e),
            "stdout": "",
            "stderr": "",
            "exit_code": -1,
        }


TOOLS = {
    "run": {
        "function": execute,
        "description": "Execute a shell command (sandboxed — destructive commands are blocked). Returns stdout, stderr, and any CTF flags found.",
    },
}
