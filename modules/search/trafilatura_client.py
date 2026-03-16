"""
Trafilatura — Open-Source Web Scraping & Content Extraction.
Replaces Firecrawl. Runs locally, no API key or external service needed.
pip install trafilatura
"""
from __future__ import annotations

import structlog

logger = structlog.get_logger()


def extract_from_url(url: str, include_links: bool = False, include_tables: bool = True) -> dict:
    """
    Extract main content from a URL as clean text/Markdown.
    Uses trafilatura's fast extraction with readability fallback.

    Args:
        url: Target URL to extract content from
        include_links: Include hyperlinks in output
        include_tables: Include table content
    """
    logger.info("Trafilatura extract", url=url)

    try:
        import trafilatura

        downloaded = trafilatura.fetch_url(url)
        if not downloaded:
            return {"url": url, "success": False, "error": "Failed to download page"}

        text = trafilatura.extract(
            downloaded,
            include_links=include_links,
            include_tables=include_tables,
            output_format="txt",
            favor_precision=True,
        )

        metadata = trafilatura.extract(
            downloaded,
            output_format="xml",
            only_with_metadata=False,
        )

        # Try to get metadata separately
        meta_dict = {}
        try:
            meta_obj = trafilatura.metadata.extract_metadata(downloaded)
            if meta_obj:
                meta_dict = {
                    "title": meta_obj.title or "",
                    "author": meta_obj.author or "",
                    "date": meta_obj.date or "",
                    "description": meta_obj.description or "",
                    "sitename": meta_obj.sitename or "",
                }
        except Exception:
            pass

        return {
            "url": url,
            "success": True,
            "content": text[:10000] if text else "",
            "content_length": len(text) if text else 0,
            "metadata": meta_dict,
        }

    except ImportError:
        logger.error("trafilatura not installed. Run: pip install trafilatura")
        return {"url": url, "success": False, "error": "trafilatura not installed"}
    except Exception as e:
        return {"url": url, "success": False, "error": str(e)}


def batch_extract(urls: list[str]) -> dict:
    """
    Extract content from multiple URLs.

    Args:
        urls: List of URLs to extract
    """
    logger.info("Trafilatura batch extract", count=len(urls))

    results = []
    for url in urls[:20]:  # Cap at 20
        result = extract_from_url(url)
        results.append(result)

    return {
        "total": len(results),
        "successful": sum(1 for r in results if r.get("success")),
        "results": results,
    }


def extract_sitemap(url: str) -> dict:
    """
    Extract all URLs from a website's sitemap.

    Args:
        url: Website URL (will look for /sitemap.xml)
    """
    logger.info("Trafilatura sitemap", url=url)

    try:
        import trafilatura
        urls = trafilatura.sitemaps.sitemap_search(url)
        url_list = list(urls) if urls else []

        return {
            "url": url,
            "sitemap_urls_found": len(url_list),
            "urls": url_list[:100],
        }
    except Exception as e:
        return {"url": url, "error": str(e), "urls": []}


TOOLS = {
    "extract": {
        "function": extract_from_url,
        "description": "Extract clean text from a URL using trafilatura (local, free, no API key).",
    },
    "batch_extract": {
        "function": batch_extract,
        "description": "Extract content from multiple URLs in batch.",
    },
    "sitemap": {
        "function": extract_sitemap,
        "description": "Discover all pages on a website via sitemap extraction.",
    },
}
