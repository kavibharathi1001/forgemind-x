from __future__ import annotations

import asyncio
import json
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

from app.core.llm_gateway import llm_gateway
from app.core.state import WorkflowState

RepairTarget = Literal["market_analysis", "competitor_analysis", "product_plan", "pitch"]


class VerifierResult(BaseModel):
    passed: bool
    failing_node: Optional[RepairTarget] = None
    feedback: str = ""


class VCCriticResult(BaseModel):
    vc_score: int = 75
    risks: List[str] = Field(default_factory=list)
    repair_needed: bool = False
    repair_target: Optional[RepairTarget] = None
    feedback: str = ""


class ArchitectCriticResult(BaseModel):
    architect_score: int = 75
    risks: List[str] = Field(default_factory=list)
    repair_needed: bool = False
    repair_target: Optional[RepairTarget] = None
    feedback: str = ""


class DualLensCriticSummary(BaseModel):
    status: Literal["passed", "repaired", "degraded"] = "passed"
    vc_score: Optional[int] = None
    architect_score: Optional[int] = None
    top_risks: List[str] = Field(default_factory=list)
    repairs_executed: int = 0
    repair_target: Optional[RepairTarget] = None
    repair_feedback: str = ""


def _extract_json_dict(raw: str) -> Dict[str, Any]:
    cleaned = (raw or "").strip()
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        return json.loads(cleaned[start : end + 1])
    return json.loads(cleaned)


async def _run_vc_critic(state: WorkflowState) -> VCCriticResult:
    idea = state.startup_idea
    market = state.market_analysis
    evidence_summary = [{"title": e.title[:80], "url": e.url} for e in state.evidence_store[:5]]

    prompt = f"""You are a Skeptical Venture Capitalist.
Evaluate market differentiation, moat strength, and unsupported/overstated market claims.
Research mode: '{state.research_mode}'. Sources: {evidence_summary if evidence_summary else 'NONE'}.
If sources are NONE, flag invented TAM/SAM/SOM dollar figures. Zero SWOT allowed.

Startup: {idea.startup_name if idea else ''} - {idea.solution if idea else ''}
Market: {(market.analysis if market else '')[:1500]}
Pitch: {(state.pitch or '')[:1500]}

Return ONLY valid JSON:
{{"vc_score": 0-100, "risks": ["risk 1", "risk 2"], "repair_needed": false, "repair_target": null or "market_analysis"|"pitch", "feedback": ""}}"""

    raw = await llm_gateway.complete_text(
        node="vc_critic",
        messages=[
            {"role": "system", "content": "You are a skeptical VC critic. Output valid JSON only."},
            {"role": "user", "content": prompt},
        ],
        tier="fast",
        temperature=0.1,
        max_tokens=450,
        traces=state.trace.llm_calls,
    )
    return VCCriticResult.model_validate(_extract_json_dict(raw))


async def _run_architect_critic(state: WorkflowState) -> ArchitectCriticResult:
    idea = state.startup_idea
    prompt = f"""You are a Principal Systems Architect.
Evaluate MVP scope realism, tech stack fit, and whether product_plan directly addresses competitor_analysis gaps. Zero SWOT allowed.

Startup: {idea.startup_name if idea else ''} | Stack: {idea.tech_stack if idea else []}
Competitors: {(state.competitor_analysis or '')[:1500]}
Product Plan: {(state.product_plan or '')[:1500]}

Return ONLY valid JSON:
{{"architect_score": 0-100, "risks": ["risk 1", "risk 2"], "repair_needed": false, "repair_target": null or "product_plan"|"competitor_analysis", "feedback": ""}}"""

    raw = await llm_gateway.complete_text(
        node="architect_critic",
        messages=[
            {"role": "system", "content": "You are a principal architect critic. Output valid JSON only."},
            {"role": "user", "content": prompt},
        ],
        tier="fast",
        temperature=0.1,
        max_tokens=450,
        traces=state.trace.llm_calls,
    )
    return ArchitectCriticResult.model_validate(_extract_json_dict(raw))


async def run_dual_lens_critic(state: WorkflowState) -> DualLensCriticSummary:
    """Run Skeptical VC + Principal Architect critics in parallel; non-fatal on partial failure."""
    vc_res, arch_res = await asyncio.gather(
        _run_vc_critic(state),
        _run_architect_critic(state),
        return_exceptions=True,
    )

    vc_ok = isinstance(vc_res, VCCriticResult)
    arch_ok = isinstance(arch_res, ArchitectCriticResult)

    if not vc_ok and not arch_ok:
        return DualLensCriticSummary(status="degraded")

    risks: List[str] = []
    repair_target: Optional[RepairTarget] = None
    repair_feedback = ""

    if vc_ok:
        risks.extend(vc_res.risks[:2])
        if vc_res.repair_needed and vc_res.repair_target:
            repair_target = vc_res.repair_target
            repair_feedback = vc_res.feedback

    if arch_ok:
        risks.extend(arch_res.risks[:2])
        if not repair_target and arch_res.repair_needed and arch_res.repair_target:
            repair_target = arch_res.repair_target
            repair_feedback = arch_res.feedback

    return DualLensCriticSummary(
        status="passed" if (vc_ok and arch_ok) else "degraded",
        vc_score=vc_res.vc_score if vc_ok else None,
        architect_score=arch_res.architect_score if arch_ok else None,
        top_risks=risks[:4],
        repairs_executed=0,
        repair_target=repair_target,
        repair_feedback=repair_feedback,
    )


async def verify_workflow(state: WorkflowState) -> VerifierResult:
    """Compatibility wrapper around Dual-Lens Critic Panel."""
    summary = await run_dual_lens_critic(state)
    return VerifierResult(
        passed=(summary.repair_target is None),
        failing_node=summary.repair_target,
        feedback=summary.repair_feedback,
    )
