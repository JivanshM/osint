"""
LangGraph Orchestrator — The brain of the OSINT God Agent.

Implements a cyclic state graph:
  plan → gather → verify → synthesize → (complete | loop back to gather)

Uses LLM to decompose missions, dispatch sub-tasks, cross-verify, and synthesize reports.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

import structlog
from langgraph.graph import StateGraph, END

from core.state import InvestigationState, InvestigationPhase
from core.llm import chat_completion, chat_completion_json
from core.tool_registry import ToolRegistry
from config.settings import settings

logger = structlog.get_logger()


# ─────────────────────────────────────────────
# Graph Nodes
# ─────────────────────────────────────────────

def plan_node(state: InvestigationState) -> dict:
    """
    Decompose the user mission into a structured investigation plan
    with sub-tasks routed to specific agents and modules.
    """
    logger.info("📋 Planning investigation", mission=state.get("mission", "")[:100])

    available = state.get("available_modules", {})
    active_modules = [k for k, v in available.items() if v]

    prompt = f"""You are the Orchestrator of an autonomous OSINT investigation system.

MISSION: {state["mission"]}

AVAILABLE MODULES (you MUST only use module names from this list):
{json.dumps(active_modules, indent=2)}

MODULE CAPABILITIES & REQUIRED QUERY PARAMETERS:

--- SEARCH ---
- search_searxng: Meta-search across 70+ engines (Google, Bing, DuckDuckGo). Query: {{"query": "search terms"}}
- search_jina: Rapid single-page text extraction from a URL. Query: {{"url": "https://..."}}
- search_trafilatura: Deep web page content extraction. Query: {{"url": "https://..."}}

--- IDENTITY ---
- identity_sherlock: Username search across 300+ social platforms. Query: {{"username": "johndoe"}}
- identity_emailrep: Email reputation and breach check. Query: {{"email": "user@example.com"}}
- identity_pwnedpasswords: Check if a password hash appears in breaches. Query: {{"password": "..."}}

--- GEOLOCATION ---
- geolocation_suncalc: Solar position calculation. Query: {{"lat": 40.7, "lng": -74.0, "date": "2024-06-15"}}
- geolocation_open_meteo: Historical weather data. Query: {{"latitude": 40.7, "longitude": -74.0}}
- geolocation_nominatim: Geocoding and reverse geocoding (OpenStreetMap). Query: {{"query": "New York"}}

--- PREDICTIVE ---
- predictive_gdelt: Global news event monitoring. Query: {{"query": "search terms"}}

--- CYBER ---
- cyber_internetdb: Shodan InternetDB — open ports/vulns for an IP. Query: {{"ip": "8.8.8.8"}}
- cyber_crtsh: Certificate transparency — discover subdomains. Query: {{"domain": "example.com"}}
- cyber_urlhaus: Malware URL database lookup. Query: {{"url": "https://..."}} or {{"domain": "example.com"}}

--- NETWORK ---
- network_opencorporates: Corporate registry search. Query: {{"query": "Company Name"}}
- network_blockchain: Bitcoin address lookup. Query: {{"address": "1A1zP1..."}}
- network_blockchair: Multi-chain blockchain explorer. Query: {{"address": "...", "chain": "bitcoin"}}

--- BREACH ---
- breach_pwnedpasswords: Password breach check (k-anonymity). Query: {{"password": "..."}}

--- OS-LEVEL TOOLS ---
- ostools_whois: Domain/IP WHOIS lookup (registrar, dates, nameservers). Query: {{"domain": "example.com"}}
- ostools_dns: DNS record enumeration (A, AAAA, MX, TXT, NS, CNAME, SOA). Query: {{"domain": "example.com"}}
- ostools_nmap: Port scanning and service detection. Query: {{"target": "example.com"}}
- ostools_harvester: Email, subdomain, IP harvesting from public sources. Query: {{"domain": "example.com"}}
- ostools_exiftool: Image/document metadata extraction. Query: {{"file_path": "/path/to/file"}}
- ostools_amass: Attack surface mapping, subdomain enumeration. Query: {{"domain": "example.com"}}
- ostools_subfinder: Fast passive subdomain discovery. Query: {{"domain": "example.com"}}
- ostools_httpx: HTTP probing — status codes, titles, tech stack. Query: {{"targets": ["example.com"]}}

INSTRUCTIONS:
1. Create 3-8 sub-tasks for this investigation
2. ONLY use module names from the AVAILABLE MODULES list above
3. Use the exact query parameter format shown above
4. Focus on modules that will actually produce results for this mission

Each sub-task should specify:
- "id": unique short identifier
- "agent": one of [recon_specialist, cyber_risk_assessor, corporate_analyst, social_sentiment_evaluator, identity_analyst]
- "description": what to investigate
- "module": which API module to use (MUST be a name from the available list)
- "query": parameters for the API call (MUST match the format shown above)

Return ONLY a valid JSON array of sub-tasks. No markdown, no explanation."""

    raw = chat_completion_json(prompt)

    try:
        sub_tasks = json.loads(raw)
        if not isinstance(sub_tasks, list):
            sub_tasks = [sub_tasks]
        for task in sub_tasks:
            task["status"] = "pending"
            task["result"] = None
            task["error"] = None
            if "id" not in task:
                task["id"] = str(uuid.uuid4())[:8]
    except json.JSONDecodeError:
        logger.error("Failed to parse plan", raw=raw[:500])
        sub_tasks = []

    logger.info("📋 Plan created", task_count=len(sub_tasks),
                modules_used=[t.get("module") for t in sub_tasks])

    return {
        "phase": InvestigationPhase.GATHERING.value,
        "plan": raw,
        "sub_tasks": sub_tasks,
        "iteration_count": state.get("iteration_count", 0),
    }


def _try_call_tool(fn, query: dict) -> dict:
    """Try to call a tool function with the given query dict as kwargs."""
    try:
        # Try passing as kwargs first
        result = fn(**query)
        return result if isinstance(result, dict) else {"data": result}
    except TypeError:
        # If kwargs don't match, try with the first value
        if query:
            first_val = list(query.values())[0]
            result = fn(first_val)
            return result if isinstance(result, dict) else {"data": result}
        raise


def gather_node(state: InvestigationState) -> dict:
    """
    Execute each sub-task by calling the appropriate API module tool.
    """
    logger.info("🔍 Gathering intelligence", task_count=len(state.get("sub_tasks", [])))

    registry = ToolRegistry()
    findings: list[dict] = list(state.get("findings", []))
    sub_tasks = list(state.get("sub_tasks", []))
    errors: list[str] = list(state.get("errors", []))

    for task in sub_tasks:
        if task.get("status") in ("done", "failed"):
            continue

        task["status"] = "running"
        module = task.get("module", "")
        query = task.get("query", {})

        logger.info("Executing sub-task", task_id=task.get("id"), module=module,
                     query_keys=list(query.keys()) if isinstance(query, dict) else "N/A")

        # Look up tools for this exact module name
        module_tools = registry.get_tools_for_module(module)

        if not module_tools:
            # Fallback: try domain-based lookup
            domain = module.split("_", 1)[0] if "_" in module else module
            module_tools = registry.get_tools_for_domain(domain)

        if not module_tools:
            # Last resort: use LLM to synthesize
            logger.warning("No tools found for module, using LLM synthesis", module=module)
            try:
                synth_prompt = f"""Based on the investigation sub-task below, provide your best analysis
using publicly available knowledge. Be factual and cite verifiable sources.

Sub-task: {task.get('description', '')}
Query parameters: {json.dumps(query)}

Provide a structured JSON response with your findings."""
                result = chat_completion_json(synth_prompt)
                task["status"] = "done"
                task["result"] = {"llm_synthesis": json.loads(result)}
                findings.append({
                    "source_module": module,
                    "source_api": "llm_synthesis",
                    "query_used": json.dumps(query),
                    "data": json.loads(result),
                    "confidence": 0.3,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "citations": ["LLM knowledge synthesis — verify independently"],
                })
            except Exception as e:
                task["status"] = "failed"
                task["error"] = str(e)
                errors.append(f"Task {task.get('id')} ({module}): {e}")
            continue

        # Execute the first matching tool
        executed = False
        for tool_name, tool_info in module_tools.items():
            try:
                fn = tool_info["function"]
                logger.info("Calling tool", tool=tool_name, query=query)
                result = _try_call_tool(fn, query if isinstance(query, dict) else {})
                task["status"] = "done"
                task["result"] = result
                findings.append({
                    "source_module": module,
                    "source_api": tool_name,
                    "query_used": json.dumps(query),
                    "data": result,
                    "confidence": 0.8,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "citations": [tool_name],
                })
                executed = True
                logger.info("Tool succeeded", tool=tool_name,
                           result_keys=list(result.keys()) if isinstance(result, dict) else "N/A")
                break
            except Exception as e:
                logger.warning("Tool failed, trying next", tool=tool_name, error=str(e))
                task["error"] = str(e)
                errors.append(f"Tool {tool_name}: {e}")

        if not executed:
            task["status"] = "failed"
            logger.error("All tools failed for task", task_id=task.get("id"), module=module)

    successful = sum(1 for t in sub_tasks if t["status"] == "done")
    failed = sum(1 for t in sub_tasks if t["status"] == "failed")
    logger.info("🔍 Gathering complete", successful=successful, failed=failed,
                total_findings=len(findings))

    return {
        "phase": InvestigationPhase.VERIFYING.value,
        "sub_tasks": sub_tasks,
        "findings": findings,
        "errors": errors,
    }


def verify_node(state: InvestigationState) -> dict:
    """
    Cross-reference findings from multiple sources.
    Use LLM to detect discrepancies and assign verification scores.
    """
    logger.info("✅ Verifying findings", finding_count=len(state.get("findings", [])))

    findings = state.get("findings", [])
    if not findings:
        return {
            "phase": InvestigationPhase.SYNTHESIZING.value,
            "verified_findings": [],
            "verification_issues": ["No findings to verify"],
        }

    # Summarize findings for LLM
    findings_summary = []
    for i, f in enumerate(findings):
        findings_summary.append({
            "index": i,
            "source": f.get("source_module", "unknown"),
            "api": f.get("source_api", "unknown"),
            "confidence": f.get("confidence", 0),
            "data_preview": str(f.get("data", {}))[:500],
        })

    prompt = f"""You are a verification analyst. Cross-reference these intelligence findings
and identify corroborations, contradictions, and reliability scores.

FINDINGS:
{json.dumps(findings_summary, indent=2)}

For each finding, return:
- "finding_index": the index number
- "verification_score": 0.0 to 1.0 (1.0 = fully corroborated)
- "corroborated_by": list of other finding indices that support this
- "discrepancies": list of contradictions found
- "assessment": brief note

Return ONLY a valid JSON array. No markdown."""

    raw = chat_completion_json(prompt)

    verified = []
    issues = []
    try:
        assessments = json.loads(raw)
        if not isinstance(assessments, list):
            assessments = [assessments]

        for assessment in assessments:
            idx = assessment.get("finding_index", 0)
            if idx < len(findings):
                verified.append({
                    "finding": findings[idx],
                    "corroborated_by": [
                        findings[j].get("source_module", "")
                        for j in assessment.get("corroborated_by", [])
                        if j < len(findings)
                    ],
                    "verification_score": assessment.get("verification_score", 0.5),
                    "discrepancies": assessment.get("discrepancies", []),
                })
                if assessment.get("discrepancies"):
                    issues.extend(assessment["discrepancies"])
    except json.JSONDecodeError:
        # If verification fails, pass through with lower confidence
        for f in findings:
            verified.append({
                "finding": f,
                "corroborated_by": [],
                "verification_score": f.get("confidence", 0.5),
                "discrepancies": [],
            })
        issues.append("Automated verification failed — findings passed through unverified")

    return {
        "phase": InvestigationPhase.SYNTHESIZING.value,
        "verified_findings": verified,
        "verification_issues": issues,
        "iteration_count": state.get("iteration_count", 0) + 1,
    }


def synthesize_node(state: InvestigationState) -> dict:
    """
    Generate the final intelligence report from verified findings.
    """
    logger.info("📄 Synthesizing report")

    verified = state.get("verified_findings", [])
    mission = state.get("mission", "Unknown mission")
    issues = state.get("verification_issues", [])

    findings_text = ""
    for i, vf in enumerate(verified):
        f = vf.get("finding", {})
        findings_text += f"""
### Finding {i+1} (Source: {f.get('source_module', 'N/A')} | API: {f.get('source_api', 'N/A')})
- Verification Score: {vf.get('verification_score', 'N/A')}
- Corroborated by: {', '.join(vf.get('corroborated_by', [])) or 'None'}
- Data: {json.dumps(f.get('data', {}), indent=2)[:2000]}
- Discrepancies: {', '.join(vf.get('discrepancies', [])) or 'None'}
"""

    prompt = f"""You are a senior intelligence analyst writing a comprehensive OSINT report.

MISSION: {mission}

VERIFIED FINDINGS:
{findings_text}

VERIFICATION ISSUES:
{json.dumps(issues)}

Generate a professional Markdown intelligence report with these sections:
1. **Executive Summary** — Key conclusions in 3-5 bullet points
2. **Legitimacy Assessment** — Score 0-100 with justification
3. **Technical Infrastructure** — DNS, hosting, SSL, ports, tech stack
4. **Cyber Risk Profile** — Security posture evaluation
5. **Corporate & Identity Intelligence** — Ownership, related entities, social presence
6. **Dark Web & Breach Exposure** — Any credential leaks or mentions
7. **Confidence Assessment** — Overall data quality and gaps
8. **Appendix: Sources & Citations** — All APIs and sources used

IMPORTANT: Base your report ONLY on the actual findings data provided above.
Do NOT fabricate or assume data that is not in the findings.
If a section has no relevant findings, say "No relevant data collected."

Use rich Markdown formatting. Be precise, cite sources, flag uncertainties.
At the top, include a SCORES summary table:
| Metric | Score (0-100) | Assessment |
For: Legitimacy, Tech Credibility, Cyber Risk, Overall Trust

Output ONLY the Markdown report."""

    report = chat_completion(prompt, max_tokens=8192)

    # Extract scores from report
    scores = {}
    try:
        scores_prompt = f"""From this report, extract numeric scores as JSON:
{report[:3000]}

Return ONLY valid JSON: {{"legitimacy": 0-100, "tech_credibility": 0-100, "cyber_risk": 0-100, "overall_trust": 0-100}}"""
        scores_raw = chat_completion_json(scores_prompt)
        scores = json.loads(scores_raw)
    except Exception:
        scores = {"note": "Score extraction failed — see report body"}

    return {
        "phase": InvestigationPhase.COMPLETE.value,
        "report": report,
        "scores": scores,
    }


# ─────────────────────────────────────────────
# Routing Logic
# ─────────────────────────────────────────────

def should_continue_gathering(state: InvestigationState) -> str:
    """After verification, decide whether to re-gather or synthesize."""
    issues = state.get("verification_issues", [])
    iteration = state.get("iteration_count", 0)
    max_iter = state.get("max_iterations", 2)

    if iteration >= max_iter:
        logger.info("Max iterations reached, proceeding to synthesis")
        return "synthesize"

    # If there are critical discrepancies, re-gather
    critical_issues = [i for i in issues if "contradict" in i.lower() or "mismatch" in i.lower()]
    if critical_issues and iteration < max_iter:
        logger.info("Critical issues detected, re-gathering", issues=critical_issues)
        return "gather"

    return "synthesize"


# ─────────────────────────────────────────────
# Graph Builder
# ─────────────────────────────────────────────

def build_investigation_graph() -> StateGraph:
    """Build and compile the LangGraph investigation pipeline."""

    graph = StateGraph(InvestigationState)

    # Add nodes
    graph.add_node("plan", plan_node)
    graph.add_node("gather", gather_node)
    graph.add_node("verify", verify_node)
    graph.add_node("synthesize", synthesize_node)

    # Set entry point
    graph.set_entry_point("plan")

    # Add edges
    graph.add_edge("plan", "gather")
    graph.add_edge("gather", "verify")
    graph.add_conditional_edges(
        "verify",
        should_continue_gathering,
        {
            "gather": "gather",
            "synthesize": "synthesize",
        }
    )
    graph.add_edge("synthesize", END)

    return graph


def run_investigation(mission: str) -> InvestigationState:
    """
    Execute a full investigation from a user mission prompt.
    Returns the final state with the report and scores.
    """
    graph = build_investigation_graph()
    app = graph.compile()

    available_modules = settings.get_available_modules()

    initial_state: InvestigationState = {
        "mission": mission,
        "mission_id": str(uuid.uuid4()),
        "started_at": datetime.now(timezone.utc).isoformat(),
        "phase": InvestigationPhase.PLANNING.value,
        "plan": "",
        "sub_tasks": [],
        "findings": [],
        "available_modules": available_modules,
        "verified_findings": [],
        "verification_issues": [],
        "report": "",
        "scores": {},
        "errors": [],
        "iteration_count": 0,
        "max_iterations": 2,
        "messages": [],
    }

    logger.info("🚀 Starting investigation", mission_id=initial_state["mission_id"])
    settings.log_status()

    final_state = app.invoke(initial_state)

    logger.info(
        "✅ Investigation complete",
        mission_id=initial_state["mission_id"],
        phase=final_state.get("phase"),
        finding_count=len(final_state.get("verified_findings", [])),
    )

    return final_state
