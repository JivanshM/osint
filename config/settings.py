"""
OSINT Agent — Centralized Configuration
ONLY the LLM key is required. All intelligence APIs are 100% free, no key needed.
"""
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field
import structlog

logger = structlog.get_logger()


class Settings(BaseSettings):
    """Configuration — only LLM_API_KEY is mandatory. Everything else is free."""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    # --- LLM (only required key) ---
    llm_api_key: str = Field(default="", description="OpenRouter or AIML API key")
    llm_base_url: str = Field(default="https://openrouter.ai/api/v1")
    llm_model: str = Field(default="google/gemini-2.0-flash-001")

    # --- Optional overrides ---
    searxng_base_url: str = Field(default="https://searx.be", description="SearXNG instance URL")

    def get_available_modules(self) -> dict[str, bool]:
        """All modules are always available — no keys needed."""
        return {
            # Module 1: Search
            "search_searxng": True,
            "search_jina": True,
            "search_trafilatura": True,

            # Module 2: Identity
            "identity_sherlock": True,
            "identity_emailrep": True,
            "identity_pwnedpasswords": True,

            # Module 3: Geolocation
            "geolocation_suncalc": True,
            "geolocation_open_meteo": True,
            "geolocation_nominatim": True,

            # Module 4: Predictive
            "predictive_gdelt": True,

            # Module 5: Cyber
            "cyber_internetdb": True,
            "cyber_crtsh": True,
            "cyber_urlhaus": True,

            # Module 6: Network
            "network_opencorporates": True,
            "network_blockchain": True,
            "network_blockchair": True,

            # Module 7: Breach
            "breach_pwnedpasswords": True,

            # Module 8: OS-Level Open-Source Tools
            "ostools_nmap": True,
            "ostools_whois": True,
            "ostools_dns": True,
            "ostools_harvester": True,
            "ostools_exiftool": True,
            "ostools_amass": True,
            "ostools_subfinder": True,
            "ostools_httpx": True,
        }

    def log_status(self):
        modules = self.get_available_modules()
        active = [k for k, v in modules.items() if v]
        logger.info("All modules active (no API keys needed)", active_count=len(active), modules=active)


settings = Settings()
