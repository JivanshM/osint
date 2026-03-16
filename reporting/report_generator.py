"""
Report Generator — Produces structured Markdown intelligence reports.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
import structlog

from core.state import InvestigationState

logger = structlog.get_logger()


def generate_report(state: InvestigationState) -> str:
    """
    Generate a comprehensive Markdown report from the final investigation state.
    This is a fallback/supplementary generator — the main report comes from the
    LLM synthesis node in the orchestrator.
    """
    mission = state.get("mission", "Unknown")
    mission_id = state.get("mission_id", "N/A")
    started = state.get("started_at", "N/A")
    phase = state.get("phase", "unknown")
    scores = state.get("scores", {})
    errors = state.get("errors", [])
    verified = state.get("verified_findings", [])

    # If orchestrator already produced a report, return it with metadata wrapper
    existing_report = state.get("report", "")
    if existing_report:
        header = f"""---
# 🔍 OSINT Investigation Report
**Mission ID:** `{mission_id}`
**Generated:** {datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}
**Investigation Started:** {started}
**Status:** {phase.upper()}
**Findings Count:** {len(verified)}
---

"""
        footer = f"""

---

## Appendix: System Metadata

| Metric | Value |
|--------|-------|
| Mission ID | `{mission_id}` |
| Phase | {phase} |
| Findings | {len(verified)} |
| Errors | {len(errors)} |
| Scores | {json.dumps(scores)} |

### Errors Encountered
{"- " + chr(10).join(f"- {e}" for e in errors) if errors else "_No errors_"}
"""
        return header + existing_report + footer

    # Fallback: Build report from raw findings
    report_parts = [
        f"# 🔍 OSINT Investigation Report",
        f"",
        f"**Mission:** {mission}",
        f"**Mission ID:** `{mission_id}`",
        f"**Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        f"**Status:** {phase.upper()}",
        f"",
    ]

    # Scores table
    if scores:
        report_parts.append("## Scores Summary")
        report_parts.append("")
        report_parts.append("| Metric | Score |")
        report_parts.append("|--------|-------|")
        for key, value in scores.items():
            report_parts.append(f"| {key.replace('_', ' ').title()} | {value} |")
        report_parts.append("")

    # Findings
    report_parts.append("## Intelligence Findings")
    report_parts.append("")

    if not verified:
        report_parts.append("_No verified findings available._")
    else:
        for i, vf in enumerate(verified, 1):
            finding = vf.get("finding", {})
            report_parts.append(f"### Finding {i}")
            report_parts.append(f"- **Source:** {finding.get('source_module', 'N/A')}")
            report_parts.append(f"- **API:** {finding.get('source_api', 'N/A')}")
            report_parts.append(f"- **Confidence:** {finding.get('confidence', 'N/A')}")
            report_parts.append(f"- **Verification Score:** {vf.get('verification_score', 'N/A')}")
            corr = vf.get('corroborated_by', [])
            report_parts.append(f"- **Corroborated by:** {', '.join(corr) if corr else 'None'}")
            disc = vf.get('discrepancies', [])
            if disc:
                report_parts.append(f"- **⚠️ Discrepancies:** {', '.join(disc)}")
            report_parts.append(f"- **Data:**")
            report_parts.append(f"```json")
            report_parts.append(json.dumps(finding.get("data", {}), indent=2, default=str)[:2000])
            report_parts.append(f"```")
            report_parts.append("")

    # Errors
    if errors:
        report_parts.append("## ⚠️ Errors During Investigation")
        report_parts.append("")
        for e in errors:
            report_parts.append(f"- {e}")
        report_parts.append("")

    return "\n".join(report_parts)


def save_report(state: InvestigationState, filepath: str | None = None) -> str:
    """Generate and save the report to disk."""
    report = generate_report(state)
    mission_id = state.get("mission_id", "report")

    if filepath is None:
        filepath = f"reports/{mission_id}.md"

    import os
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(report)

    logger.info("Report saved", path=filepath, length=len(report))
    return filepath
