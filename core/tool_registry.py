"""
Tool Registry — All tools are free and require zero API keys.
Maps settings module names (e.g. "ostools_whois") to importable tool functions.
"""
from __future__ import annotations

import importlib
import structlog
from typing import Callable, Any

logger = structlog.get_logger()

# Explicit mapping: settings module name → (python import path, tool prefix in registry)
_MODULE_MAP: dict[str, tuple[str, str]] = {
    # Module 1: Search
    "search_searxng":       ("modules.search.searxng_client",        "searxng"),
    "search_jina":          ("modules.search.jina_client",           "jina"),
    "search_trafilatura":   ("modules.search.trafilatura_client",    "trafilatura"),

    # Module 2: Identity
    "identity_sherlock":    ("modules.identity.sherlock_client",      "sherlock"),
    "identity_emailrep":    ("modules.identity.emailrep",            "emailrep"),
    "identity_pwnedpasswords": ("modules.identity.pwnedpasswords",   "pwnedpasswords"),

    # Module 3: Geolocation
    "geolocation_suncalc":  ("modules.geolocation.suncalc",          "suncalc"),
    "geolocation_open_meteo": ("modules.geolocation.open_meteo",     "open_meteo"),
    "geolocation_nominatim": ("modules.geolocation.nominatim",       "nominatim"),

    # Module 4: Predictive
    "predictive_gdelt":     ("modules.predictive.gdelt",             "gdelt"),

    # Module 5: Cyber
    "cyber_internetdb":     ("modules.cyber.internetdb",             "internetdb"),
    "cyber_crtsh":          ("modules.cyber.crtsh",                  "crtsh"),
    "cyber_urlhaus":        ("modules.cyber.urlhaus",                "urlhaus"),

    # Module 6: Network
    "network_opencorporates": ("modules.network.opencorporates",     "opencorporates"),
    "network_blockchain":   ("modules.network.blockchain_client",    "blockchain"),
    "network_blockchair":   ("modules.network.blockchair",           "blockchair"),

    # Module 7: Breach
    "breach_pwnedpasswords": ("modules.darkweb.pwnedpasswords",     "breach_pwned"),

    # Module 8: OS-Level Tools
    "ostools_nmap":         ("modules.ostools.nmap_client",          "ostools_nmap"),
    "ostools_whois":        ("modules.ostools.whois_client",         "ostools_whois"),
    "ostools_dns":          ("modules.ostools.dig_client",           "ostools_dns"),
    "ostools_harvester":    ("modules.ostools.theharvester_client",  "ostools_harvester"),
    "ostools_exiftool":     ("modules.ostools.exiftool_client",      "ostools_exiftool"),
    "ostools_amass":        ("modules.ostools.amass_client",         "ostools_amass"),
    "ostools_subfinder":    ("modules.ostools.subfinder_client",     "ostools_subfinder"),
    "ostools_httpx":        ("modules.ostools.httpx_scanner",        "ostools_httpx"),

    # Module 9: CTF Pentesting Tools
    "ctf_dirbust":          ("modules.ctf.gobuster_client",          "dirbust"),
    "ctf_vulnscan":         ("modules.ctf.nikto_client",             "vulnscan"),
    "ctf_bruteforce":       ("modules.ctf.hydra_client",             "bruteforce"),
    "ctf_smb":              ("modules.ctf.enum4linux_client",        "smb"),
    "ctf_http":             ("modules.ctf.curl_client",              "curl"),
    "ctf_exploits":         ("modules.ctf.searchsploit_client",      "exploits"),
    "ctf_shell":            ("modules.ctf.shell_executor",           "shell"),
}


class ToolRegistry:
    """Central registry — maps module names to tool functions."""

    def __init__(self):
        self._tools: dict[str, dict[str, Any]] = {}
        # Map from settings module name → list of tool keys
        self._module_to_tools: dict[str, list[str]] = {}
        self._register_all()

    def _register_all(self):
        for module_name, (import_path, prefix) in _MODULE_MAP.items():
            self._register_module(import_path, prefix, module_name)
        logger.info("Tool registry initialized", tool_count=len(self._tools),
                    module_count=len(self._module_to_tools))

    def _register_module(self, module_path: str, prefix: str, module_name: str):
        try:
            mod = importlib.import_module(module_path)
            if hasattr(mod, "TOOLS"):
                tool_keys = []
                for name, tool_info in mod.TOOLS.items():
                    full_name = f"{prefix}.{name}"
                    self._tools[full_name] = tool_info
                    tool_keys.append(full_name)
                    logger.debug("Registered tool", tool=full_name, module=module_name)
                self._module_to_tools[module_name] = tool_keys
        except Exception as e:
            logger.warning("Failed to register module", module=module_path, error=str(e))

    def get_tools_for_module(self, module_name: str) -> dict[str, Any]:
        """Get all tools for a specific settings module name (e.g. 'ostools_whois')."""
        tool_keys = self._module_to_tools.get(module_name, [])
        return {k: self._tools[k] for k in tool_keys if k in self._tools}

    def get_tools_for_domain(self, domain: str) -> dict[str, Any]:
        """Fallback: get all tools whose key starts with the given domain prefix."""
        return {k: v for k, v in self._tools.items() if k.startswith(domain)}

    def get_tool(self, name: str) -> Callable | None:
        tool = self._tools.get(name)
        return tool["function"] if tool else None

    def list_tools(self) -> list[dict[str, str]]:
        return [{"name": k, "description": v.get("description", "")} for k, v in self._tools.items()]

    def list_modules(self) -> dict[str, list[str]]:
        """List all module names and their registered tool keys."""
        return dict(self._module_to_tools)

    def get_all_tools(self) -> dict[str, Any]:
        return dict(self._tools)
