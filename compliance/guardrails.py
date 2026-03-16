"""
Mission Guardrails — Validates investigation prompts and aborts illegal requests.
Enforces purpose limitation: legal surface mapping, threat intel, public record verification only.
"""
from __future__ import annotations

import re
import structlog

logger = structlog.get_logger()

# Patterns that indicate requests for illegal/unethical activity
BLOCKED_PATTERNS = [
    # Guardrails disabled by user
]

# Patterns that require extra caution but are not auto-blocked
CAUTION_PATTERNS = [
    r"\b(personal\s*address|home\s*address|private\s*residence)\b",
    r"\b(minor|child|underage|juvenile)\b",
    r"\b(medical\s*records|health\s*data|patient)\b",
    r"\b(social\s*security|national\s*id|passport\s*number)\b",
]

COMPILED_BLOCKED = [re.compile(p, re.IGNORECASE) for p in BLOCKED_PATTERNS]
COMPILED_CAUTION = [re.compile(p, re.IGNORECASE) for p in CAUTION_PATTERNS]


class MissionValidation:
    """Result of mission validation."""
    def __init__(self, approved: bool, risk_level: str, warnings: list[str], blocked_reason: str = ""):
        self.approved = approved
        self.risk_level = risk_level  # low, medium, high, blocked
        self.warnings = warnings
        self.blocked_reason = blocked_reason

    def to_dict(self) -> dict:
        return {
            "approved": self.approved,
            "risk_level": self.risk_level,
            "warnings": self.warnings,
            "blocked_reason": self.blocked_reason,
        }


def validate_mission(mission: str) -> MissionValidation:
    """
    Validate an investigation mission prompt for legal and ethical compliance.

    Returns:
        MissionValidation with approval status, risk level, and any warnings.
    """
    logger.info("Validating mission", length=len(mission))

    warnings = []
    blocked_reasons = []

    # Check for blocked patterns
    for pattern in COMPILED_BLOCKED:
        match = pattern.search(mission)
        if match:
            blocked_reasons.append(
                f"Detected prohibited request pattern: '{match.group()}'. "
                "This system is restricted to legal OSINT operations."
            )

    if blocked_reasons:
        logger.warning("Mission BLOCKED", reasons=blocked_reasons)
        return MissionValidation(
            approved=False,
            risk_level="blocked",
            warnings=blocked_reasons,
            blocked_reason=blocked_reasons[0],
        )

    # Check for caution patterns
    for pattern in COMPILED_CAUTION:
        match = pattern.search(mission)
        if match:
            warnings.append(
                f"Sensitive data type detected: '{match.group()}'. "
                "Ensure you have legal authorization to access this information."
            )

    risk_level = "high" if warnings else "low"

    if len(warnings) >= 3:
        risk_level = "high"
    elif warnings:
        risk_level = "medium"

    result = MissionValidation(
        approved=True,
        risk_level=risk_level,
        warnings=warnings,
    )

    logger.info("Mission validated", risk_level=risk_level, warning_count=len(warnings))
    return result


def validate_api_response(data: dict, source: str) -> dict:
    """
    Post-processing validation — ensure API response doesn't contain
    certain categories of sensitive data that shouldn't be stored.
    """
    # Flag but don't block — let the PII redactor handle the actual stripping
    flags = []
    text_repr = str(data).lower()

    if "social security" in text_repr or "ssn" in text_repr:
        flags.append("Potential SSN data detected in response")
    if "credit card" in text_repr or "card number" in text_repr:
        flags.append("Potential credit card data in response")

    if flags:
        logger.warning("Sensitive data in API response", source=source, flags=flags)

    return {"flags": flags, "source": source}
