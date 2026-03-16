"""
FastAPI Server — REST API for the OSINT & CTF Agent.
Endpoints for launching investigations, CTF attacks, and retrieving reports.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

import structlog
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config.settings import settings
from compliance.guardrails import validate_mission
from core.orchestrator import run_investigation
from core.ctf_orchestrator import run_ctf_attack
from reporting.report_generator import generate_report, save_report

logger = structlog.get_logger()

app = FastAPI(
    title="OSINT God Agent API",
    description="Autonomous Multi-Agent Open-Source Intelligence & CTF System",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory stores
investigations: dict[str, dict] = {}
ctf_attacks: dict[str, dict] = {}


# ─── Request / Response Models ────────────────────────────────

class InvestigationRequest(BaseModel):
    mission: str = Field(..., description="The investigation mission prompt")
    max_iterations: int = Field(default=2, ge=1, le=5)


class InvestigationResponse(BaseModel):
    investigation_id: str
    status: str
    message: str


class ReportResponse(BaseModel):
    investigation_id: str
    status: str
    report: str | None = None
    scores: dict[str, Any] | None = None
    errors: list[str] | None = None


class HealthResponse(BaseModel):
    status: str
    available_modules: dict[str, bool]
    llm_configured: bool
    timestamp: str


class CTFAttackRequest(BaseModel):
    target: str = Field(..., description="Target IP, hostname, or natural language")
    ssh_user: str = Field(default="", description="SSH username")
    ssh_pass: str = Field(default="", description="SSH password")
    ssh_port: int = Field(default=0, description="SSH port (0 = auto-detect)")
    notes: str = Field(default="", description="Optional notes")


class CTFAttackResponse(BaseModel):
    attack_id: str
    status: str
    message: str


class CTFReportResponse(BaseModel):
    attack_id: str
    status: str
    target: str
    flags_found: list[str] | None = None
    command_history: list[dict] | None = None
    llm_reasoning: list[dict] | None = None
    report: str | None = None
    errors: list[str] | None = None
    iteration: int = 0


# ─── Background Task Runners ─────────────────────────────────

def _run_investigation_background(investigation_id: str, mission: str, max_iterations: int):
    try:
        investigations[investigation_id]["status"] = "running"
        final_state = run_investigation(mission)
        report = generate_report(final_state)
        save_report(final_state, f"reports/{investigation_id}.md")
        investigations[investigation_id].update({
            "status": "complete",
            "report": report,
            "scores": final_state.get("scores", {}),
            "errors": final_state.get("errors", []),
            "completed_at": datetime.now(timezone.utc).isoformat(),
        })
    except Exception as e:
        logger.error("Investigation failed", investigation_id=investigation_id, error=str(e))
        investigations[investigation_id].update({"status": "failed", "errors": [str(e)]})


async def _run_ctf_attack_background(attack_id: str, target: str,
                                      ssh_user: str = "", ssh_pass: str = "",
                                      ssh_port: int = 0):
    try:
        ctf_attacks[attack_id]["status"] = "running"

        async def live_callback(state_update):
            """Update in-memory store on each node execution."""
            ctf_attacks[attack_id].update({
                "flags_found": state_update.get("flags_found", []),
                "command_history": state_update.get("command_history", []),
                "llm_reasoning": state_update.get("llm_reasoning", []),
                "report": state_update.get("report", ""),
                "iteration": state_update.get("iteration", 0),
                "phase": state_update.get("phase", ""),
            })

        final_state = await run_ctf_attack(
            target, callback=live_callback,
            ssh_user=ssh_user, ssh_pass=ssh_pass, ssh_port=ssh_port
        )
        ctf_attacks[attack_id].update({
            "status": "complete",
            "target": target,
            "flags_found": final_state.get("flags_found", []),
            "command_history": final_state.get("command_history", []),
            "llm_reasoning": final_state.get("llm_reasoning", []),
            "report": final_state.get("report", ""),
            "errors": final_state.get("errors", []),
            "iteration": final_state.get("iteration", 0),
            "completed_at": datetime.now(timezone.utc).isoformat(),
        })
    except Exception as e:
        logger.error("CTF attack failed", attack_id=attack_id, error=str(e))
        ctf_attacks[attack_id].update({"status": "failed", "errors": [str(e)]})


# ─── OSINT Endpoints ─────────────────────────────────────────

@app.post("/investigate", response_model=InvestigationResponse)
async def start_investigation(req: InvestigationRequest, bg: BackgroundTasks):
    validation = validate_mission(req.mission)
    if not validation.approved:
        raise HTTPException(status_code=400, detail={
            "error": "Mission rejected by compliance guardrails",
            "reason": validation.blocked_reason, "risk_level": validation.risk_level,
        })
    investigation_id = str(uuid.uuid4())
    investigations[investigation_id] = {
        "id": investigation_id, "mission": req.mission, "status": "queued",
        "started_at": datetime.now(timezone.utc).isoformat(), "warnings": validation.warnings,
    }
    bg.add_task(_run_investigation_background, investigation_id, req.mission, req.max_iterations)
    return InvestigationResponse(
        investigation_id=investigation_id, status="queued",
        message=f"Investigation launched. Poll GET /investigations/{investigation_id} for results.",
    )


@app.get("/investigations/{investigation_id}", response_model=ReportResponse)
async def get_investigation(investigation_id: str):
    inv = investigations.get(investigation_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")
    return ReportResponse(investigation_id=investigation_id, status=inv["status"],
        report=inv.get("report"), scores=inv.get("scores"), errors=inv.get("errors"))


@app.get("/investigations")
async def list_investigations():
    return [{"id": inv["id"], "mission": inv["mission"][:100], "status": inv["status"],
             "started_at": inv.get("started_at")} for inv in investigations.values()]


# ─── CTF Attack Endpoints ────────────────────────────────────

@app.post("/ctf/attack", response_model=CTFAttackResponse)
async def launch_ctf_attack(req: CTFAttackRequest, bg: BackgroundTasks):
    attack_id = str(uuid.uuid4())
    ctf_attacks[attack_id] = {
        "id": attack_id, "target": req.target, "status": "queued",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "flags_found": [], "command_history": [],
        "llm_reasoning": [], "errors": [], "iteration": 0, "report": "",
    }
    bg.add_task(_run_ctf_attack_background, attack_id, req.target,
               req.ssh_user, req.ssh_pass, req.ssh_port)
    return CTFAttackResponse(attack_id=attack_id, status="queued",
        message=f"CTF attack launched against {req.target}. Poll GET /ctf/attacks/{attack_id}.")


@app.get("/ctf/attacks/{attack_id}", response_model=CTFReportResponse)
async def get_ctf_attack(attack_id: str):
    atk = ctf_attacks.get(attack_id)
    if not atk:
        raise HTTPException(status_code=404, detail="CTF attack not found")
    return CTFReportResponse(
        attack_id=attack_id, status=atk["status"], target=atk["target"],
        flags_found=atk.get("flags_found", []),
        command_history=atk.get("command_history", []),
        llm_reasoning=atk.get("llm_reasoning", []),
        report=atk.get("report"), errors=atk.get("errors", []),
        iteration=atk.get("iteration", 0),
    )


@app.get("/ctf/attacks")
async def list_ctf_attacks():
    return [{"id": atk["id"], "target": atk["target"], "status": atk["status"],
             "started_at": atk.get("started_at"), "flags_found": atk.get("flags_found", []),
             "iteration": atk.get("iteration", 0)} for atk in ctf_attacks.values()]


# ─── System Endpoints ────────────────────────────────────────

@app.get("/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(
        status="operational", available_modules=settings.get_available_modules(),
        llm_configured=bool(settings.llm_api_key),
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@app.get("/modules")
async def list_modules():
    modules = settings.get_available_modules()
    return {"total": len(modules), "active": sum(1 for v in modules.values() if v),
            "inactive": sum(1 for v in modules.values() if not v), "modules": modules}
