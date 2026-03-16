"""
OpenCorporates — Global Corporate Registry Search.
Largest open database of companies: 204M+ entities across 140+ jurisdictions.
TigerGraph backend supporting 5-degree-of-separation searches.
"""
from __future__ import annotations

import httpx
import structlog

from config.settings import settings

logger = structlog.get_logger()

BASE_URL = "https://api.opencorporates.com/v0.4"


def _params(extra: dict = None) -> dict:
    p = {}
    if settings.opencorporates_api_key:
        p["api_token"] = settings.opencorporates_api_key
    if extra:
        p.update(extra)
    return p


def search_companies(
    query: str,
    jurisdiction: str = "",
    status: str = "",
    limit: int = 30,
) -> dict:
    """
    Search the global corporate registry for companies.

    Args:
        query: Company name search term
        jurisdiction: Jurisdiction code (e.g., "us_de" for Delaware, "gb" for UK)
        status: Filter by status — "Active", "Dissolved", "Inactive"
        limit: Max results (max 100)
    """
    logger.info("OpenCorporates company search", query=query)

    params = _params({"q": query, "per_page": min(limit, 100)})
    if jurisdiction:
        params["jurisdiction_code"] = jurisdiction
    if status:
        params["current_status"] = status

    with httpx.Client(timeout=30.0) as client:
        resp = client.get(f"{BASE_URL}/companies/search", params=params)
        resp.raise_for_status()

    data = resp.json()
    companies = data.get("results", {}).get("companies", [])

    return {
        "query": query,
        "total_count": data.get("results", {}).get("total_count", 0),
        "companies": [
            {
                "name": c.get("company", {}).get("name"),
                "company_number": c.get("company", {}).get("company_number"),
                "jurisdiction": c.get("company", {}).get("jurisdiction_code"),
                "status": c.get("company", {}).get("current_status"),
                "incorporation_date": c.get("company", {}).get("incorporation_date"),
                "dissolution_date": c.get("company", {}).get("dissolution_date"),
                "company_type": c.get("company", {}).get("company_type"),
                "registered_address": c.get("company", {}).get("registered_address_in_full"),
                "opencorporates_url": c.get("company", {}).get("opencorporates_url"),
            }
            for c in companies
        ],
    }


def search_officers(name: str, jurisdiction: str = "", limit: int = 30) -> dict:
    """
    Search for company officers (directors, secretaries, etc.) by name.
    Maps every directorship an individual holds globally.

    Args:
        name: Person's name
        jurisdiction: Optional jurisdiction filter
        limit: Max results
    """
    logger.info("OpenCorporates officer search", name=name)

    params = _params({"q": name, "per_page": min(limit, 100)})
    if jurisdiction:
        params["jurisdiction_code"] = jurisdiction

    with httpx.Client(timeout=30.0) as client:
        resp = client.get(f"{BASE_URL}/officers/search", params=params)
        resp.raise_for_status()

    data = resp.json()
    officers = data.get("results", {}).get("officers", [])

    return {
        "name": name,
        "total_count": data.get("results", {}).get("total_count", 0),
        "officers": [
            {
                "name": o.get("officer", {}).get("name"),
                "position": o.get("officer", {}).get("position"),
                "start_date": o.get("officer", {}).get("start_date"),
                "end_date": o.get("officer", {}).get("end_date"),
                "company_name": o.get("officer", {}).get("company", {}).get("name"),
                "company_number": o.get("officer", {}).get("company", {}).get("company_number"),
                "jurisdiction": o.get("officer", {}).get("company", {}).get("jurisdiction_code"),
            }
            for o in officers
        ],
    }


def get_company_details(jurisdiction: str, company_number: str) -> dict:
    """
    Get detailed information about a specific company.

    Args:
        jurisdiction: Jurisdiction code (e.g., "us_de")
        company_number: Company registration number
    """
    logger.info("OpenCorporates company detail", jurisdiction=jurisdiction, number=company_number)

    with httpx.Client(timeout=30.0) as client:
        resp = client.get(
            f"{BASE_URL}/companies/{jurisdiction}/{company_number}",
            params=_params(),
        )
        resp.raise_for_status()

    return resp.json().get("results", {}).get("company", {})


TOOLS = {
    "search_companies": {
        "function": search_companies,
        "description": "Search 204M+ companies across 140+ jurisdictions in the OpenCorporates registry.",
    },
    "search_officers": {
        "function": search_officers,
        "description": "Search for company directors/officers by name — reveals all directorships globally.",
    },
    "company_details": {
        "function": get_company_details,
        "description": "Get detailed company filing data (officers, filings, addresses) by jurisdiction + number.",
    },
}
