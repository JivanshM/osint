"""
PII Redaction Pipeline.
Uses Microsoft Presidio to detect and strip PII before storing intelligence.
"""
from __future__ import annotations

import structlog
from typing import Any

logger = structlog.get_logger()

# Lazy-load Presidio to avoid import overhead if not used
_analyzer = None
_anonymizer = None


def _get_analyzer():
    global _analyzer
    if _analyzer is None:
        try:
            from presidio_analyzer import AnalyzerEngine
            _analyzer = AnalyzerEngine()
            logger.info("Presidio AnalyzerEngine initialized")
        except ImportError:
            logger.warning("presidio-analyzer not installed, PII redaction disabled")
    return _analyzer


def _get_anonymizer():
    global _anonymizer
    if _anonymizer is None:
        try:
            from presidio_anonymizer import AnonymizerEngine
            _anonymizer = AnonymizerEngine()
        except ImportError:
            logger.warning("presidio-anonymizer not installed")
    return _anonymizer


PII_ENTITIES = [
    "PERSON",
    "PHONE_NUMBER",
    "EMAIL_ADDRESS",
    "CREDIT_CARD",
    "IBAN_CODE",
    "US_SSN",
    "US_DRIVER_LICENSE",
    "US_PASSPORT",
    "US_BANK_NUMBER",
    "UK_NHS",
    "IP_ADDRESS",
    "LOCATION",
    "DATE_TIME",
    "NRP",  # Nationality, Religion, Political group
]


def redact_text(
    text: str,
    entities: list[str] | None = None,
    language: str = "en",
    score_threshold: float = 0.5,
) -> dict:
    """
    Detect and redact PII from raw text.

    Args:
        text: Raw text to process
        entities: PII types to detect (defaults to all)
        language: Text language code
        score_threshold: Minimum confidence threshold for detection
    """
    analyzer = _get_analyzer()
    anonymizer = _get_anonymizer()

    if analyzer is None or anonymizer is None:
        logger.warning("PII redaction unavailable — returning original text")
        return {"redacted_text": text, "pii_detected": [], "engine_available": False}

    entities_to_check = entities or PII_ENTITIES

    results = analyzer.analyze(
        text=text,
        entities=entities_to_check,
        language=language,
        score_threshold=score_threshold,
    )

    anonymized = anonymizer.anonymize(text=text, analyzer_results=results)

    pii_found = [
        {
            "type": r.entity_type,
            "score": round(r.score, 2),
            "start": r.start,
            "end": r.end,
        }
        for r in results
    ]

    logger.info("PII redaction complete", entities_found=len(pii_found))

    return {
        "redacted_text": anonymized.text,
        "pii_detected": pii_found,
        "pii_count": len(pii_found),
        "engine_available": True,
    }


def redact_dict(data: dict, text_fields: list[str] | None = None) -> dict:
    """
    Recursively redact PII from string values in a dictionary.

    Args:
        data: Dictionary with potential PII in string values
        text_fields: If specified, only redact these field names
    """
    redacted = {}
    for key, value in data.items():
        if isinstance(value, str):
            if text_fields is None or key in text_fields:
                result = redact_text(value)
                redacted[key] = result["redacted_text"]
            else:
                redacted[key] = value
        elif isinstance(value, dict):
            redacted[key] = redact_dict(value, text_fields)
        elif isinstance(value, list):
            redacted[key] = [
                redact_dict(item, text_fields) if isinstance(item, dict)
                else redact_text(item)["redacted_text"] if isinstance(item, str) and (text_fields is None or key in text_fields)
                else item
                for item in value
            ]
        else:
            redacted[key] = value
    return redacted
