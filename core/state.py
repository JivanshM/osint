"""
Investigation State Schema for LangGraph.
Defines the typed state that flows through every node of the investigation graph.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, TypedDict


class InvestigationPhase(str, Enum):
    PLANNING = "planning"
    GATHERING = "gathering"
    VERIFYING = "verifying"
    SYNTHESIZING = "synthesizing"
    COMPLETE = "complete"
    FAILED = "failed"


class SubTask(TypedDict, total=False):
    """A sub-task delegated to a specialized agent."""
    id: str
    agent: str  # Which agent handles this
    description: str
    module: str  # Which API module to use
    query: dict[str, Any]
    status: str  # pending | running | done | failed
    result: dict[str, Any] | None
    error: str | None


class Finding(TypedDict, total=False):
    """A single intelligence finding from any module."""
    source_module: str
    source_api: str
    query_used: str
    data: dict[str, Any]
    confidence: float  # 0.0 - 1.0
    timestamp: str
    citations: list[str]


class VerifiedFinding(TypedDict, total=False):
    """A cross-verified finding with corroboration info."""
    finding: Finding
    corroborated_by: list[str]  # other source_modules that confirm
    verification_score: float  # 0.0 - 1.0
    discrepancies: list[str]


class InvestigationState(TypedDict, total=False):
    """
    The top-level state flowing through the LangGraph investigation pipeline.
    Every node reads/writes from this state.
    """
    # --- Mission ---
    mission: str  # Original user prompt
    mission_id: str  # Unique investigation identifier
    started_at: str  # ISO timestamp

    # --- Planning ---
    phase: str  # Current InvestigationPhase
    plan: str  # LLM-generated investigation plan (text)
    sub_tasks: list[SubTask]

    # --- Data Gathering ---
    findings: list[Finding]
    available_modules: dict[str, bool]  # Which API modules are configured

    # --- Verification ---
    verified_findings: list[VerifiedFinding]
    verification_issues: list[str]

    # --- Synthesis ---
    report: str  # Final Markdown report
    scores: dict[str, float]  # e.g. legitimacy_score, tech_credibility, etc.

    # --- Meta ---
    errors: list[str]
    iteration_count: int  # Track gather→verify loops
    max_iterations: int

    # --- Messages (for LangGraph compatibility) ---
    messages: list[Any]
