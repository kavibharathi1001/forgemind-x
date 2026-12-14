from __future__ import annotations

import asyncio
import json
import logging
import os
import time
import uuid
from typing import Any, Awaitable, Callable, Dict, List, Optional

from app.agents.competitor_agent import run_competitor_agent
from app.agents.idea_agent import pick_strategic_angle, run_idea_agent
from app.agents.market_agent import run_market_agent
from app.agents.pitch_generator import run_pitch_agent
from app.agents.product_agent import run_product_agent
from app.agents.verifier_agent import DualLensCriticSummary, run_dual_lens_critic
from app.core.guardrails import run_output_guardrails, validate_niche_input
from app.core.llm_gateway import llm_gateway
from app.core.state import MarketAnalysis, RepairRecord, WorkflowState
from app.db import repository
from app.services.cache import make_cache_key, normalize_niche, workflow_cache
from app.services.crag_evaluator import run_crag_loop
from app.services.episodic_memory import episodic_memory
from app.services.search_router import search_router

logger = logging.getLogger("forgemind.orchestrator")


def _build_search_queries(state: WorkflowState) -> List[str]:
    """Generate 2-3 focused search queries deterministically without an extra LLM round-trip."""
    idea = state.startup_idea
    if not idea:
        return [f"{state.niche} market size trends", f"{state.niche} top competitors"]

    return [
        f"{state.niche} market size growth trends",
        f"{state.niche} top competitors platforms",
        f"{idea.startup_name} {state.niche} industry report",
    ]


async def run_verified_blackboard_dag(
    raw_niche: str,
    request_id: str = "",
    angle: Optional[str] = None,
    allow_cache: bool = False,
    user_id: Optional[str] = None,
    guest_id: Optional[str] = None,
    progress_callback: Optional[Callable[[str, str, int], Awaitable[None]]] = None,
) -> Dict[str, Any]:
    """
    Verified Blackboard DAG (VB-DAG) Orchestrator with:
    - Cross-Session Episodic Memory (SQLite recall & persist)
    - Corrective RAG (CRAG) evidence evaluator + 1-hop rewrite
    - Parallel Market & Competitor analysis
    - Blackboard-aware Product & Pitch synthesis
    - Bounded Adversarial Dual-Lens Critic Panel (VC + Architect)
    - Granular node_trace telemetry
    """
    t0 = time.perf_counter()
    req_id = request_id or uuid.uuid4().hex[:12]
    agent_timeout = float(os.getenv("AGENT_TIMEOUT_SECONDS", "45"))
    node_trace: List[Dict[str, Any]] = []

    async def _emit(stage: str, message: str, progress: int) -> None:
        if progress_callback is not None:
            await progress_callback(stage, message, progress)

    # Stage 0: Input Guardrail & Optional Cache Lookup
    cleaned_niche = validate_niche_input(raw_niche)
    norm_niche = normalize_niche(cleaned_niche)
    cache_key = make_cache_key("workflow", norm_niche)

    if allow_cache:
        cached = await workflow_cache.get(cache_key)
        if cached is not None:
            cached_meta = dict(cached.get("meta", {}))
            cached_meta["cache_hit"] = True
            cached_meta["request_id"] = req_id
            await _emit("done", "Loaded verified startup package from cache.", 100)
            return {"workflow": cached["workflow"], "meta": cached_meta}

    state = WorkflowState(niche=cleaned_niche, normalized_niche=norm_niche)
    state.trace.request_id = req_id

    # Stage 1: Idea Novelty Engine + Idea Agent
    prior_concepts = await repository.get_recent_concepts_for_niche(norm_niche, limit=8)
    chosen_angle = pick_strategic_angle(angle, prior_concepts)
    await _emit("idea", f"Synthesizing startup ({chosen_angle})...", 15)
    t_node = time.perf_counter()
    state.startup_idea = await asyncio.wait_for(
        run_idea_agent(state, strategic_angle=chosen_angle, prior_concepts=prior_concepts),
        timeout=agent_timeout,
    )
    node_trace.append({
        "node": "idea_agent",
        "status": "completed",
        "latency_ms": round((time.perf_counter() - t_node) * 1000, 1),
        "model": llm_gateway.primary_model,
        "detail": state.startup_idea.startup_name,
    })

    # Stage 2a: Episodic Memory Recall
    await _emit("memory", "Checking cross-session episodic memory...", 25)
    t_node = time.perf_counter()
    recalled = await episodic_memory.recall(norm_niche, limit=3)
    node_trace.append({
        "node": "episodic_memory_recall",
        "status": "hit" if recalled else "miss",
        "latency_ms": round((time.perf_counter() - t_node) * 1000, 1),
        "model": "sqlite",
        "detail": f"recalled={len(recalled)}",
    })

    # Stage 2b: Deterministic Query Builder + Concurrent SearchRouter + CRAG Loop
    await _emit("research", "Running CRAG live web research & evidence evaluation...", 40)
    t_node = time.perf_counter()
    queries = _build_search_queries(state)
    live_evidence, research_mode = await search_router.search_queries(queries)

    # Merge recalled episodic memory items (deduplicated)
    seen_urls = {e.url for e in live_evidence}
    combined_evidence = list(live_evidence)
    for item in recalled:
        if item.url not in seen_urls:
            seen_urls.add(item.url)
            combined_evidence.append(item)

    final_evidence, final_mode, crag_meta = await run_crag_loop(
        niche=cleaned_niche,
        idea=state.startup_idea,
        evidence=combined_evidence,
        research_mode=research_mode,
        traces=state.trace.llm_calls,
    )
    state.evidence_store = final_evidence
    state.research_mode = final_mode  # type: ignore[assignment]
    node_trace.append({
        "node": "crag_research",
        "status": crag_meta["status"],
        "latency_ms": round((time.perf_counter() - t_node) * 1000, 1),
        "model": llm_gateway.fast_model if crag_meta["corrective_hop_used"] else "search_router",
        "detail": f"evidence={len(final_evidence)}, score={crag_meta['coverage_score']}",
    })

    # Stage 3: Parallel Market & Competitor Analysis (non-fatal partial-failure degradation)
    await _emit("analysis", "Running parallel market & competitor analysis...", 58)
    t_node = time.perf_counter()
    market_task = asyncio.wait_for(run_market_agent(state), timeout=agent_timeout)
    competitor_task = asyncio.wait_for(run_competitor_agent(state), timeout=agent_timeout)
    market_res, competitor_res = await asyncio.gather(
        market_task, competitor_task, return_exceptions=True
    )

    if isinstance(market_res, Exception):
        state.repair_history.append(
            RepairRecord(node="market_analysis", reason=f"Degraded fallback: {type(market_res).__name__}", attempt=0)
        )
        state.market_analysis = MarketAnalysis(
            analysis="[Degraded Mode] Live market synthesis timed out or failed; no fabricated statistics shown.",
            sources=[],
        )
        m_status = "degraded"
    else:
        state.market_analysis = market_res
        m_status = "completed"

    if isinstance(competitor_res, Exception):
        state.repair_history.append(
            RepairRecord(node="competitor_analysis", reason=f"Degraded fallback: {type(competitor_res).__name__}", attempt=0)
        )
        state.competitor_analysis = (
            "[Degraded Mode] Competitor analysis timed out or failed; proceed with core differentiation."
        )
        c_status = "degraded"
    else:
        state.competitor_analysis = competitor_res
        c_status = "completed"

    node_trace.append({
        "node": "market_&_competitor_parallel",
        "status": "completed" if (m_status == "completed" and c_status == "completed") else "degraded",
        "latency_ms": round((time.perf_counter() - t_node) * 1000, 1),
        "model": f"{llm_gateway.primary_model} | {llm_gateway.fast_model}",
        "detail": f"market={m_status}, competitor={c_status}",
    })

    # Stage 4: Context-Aware Product Strategy
    await _emit("product", "Designing MVP product roadmap...", 72)
    t_node = time.perf_counter()
    state.product_plan = await asyncio.wait_for(run_product_agent(state), timeout=agent_timeout)
    node_trace.append({
        "node": "product_agent",
        "status": "completed",
        "latency_ms": round((time.perf_counter() - t_node) * 1000, 1),
        "model": llm_gateway.primary_model,
        "detail": "blackboard-aware",
    })

    # Stage 5: Full-Context Pitch
    await _emit("pitch", "Crafting investor pitch...", 85)
    t_node = time.perf_counter()
    state.pitch = await asyncio.wait_for(run_pitch_agent(state), timeout=agent_timeout)
    node_trace.append({
        "node": "pitch_generator",
        "status": "completed",
        "latency_ms": round((time.perf_counter() - t_node) * 1000, 1),
        "model": llm_gateway.primary_model,
        "detail": "full-context",
    })

    # Stage 6: Bounded Adversarial Dual-Lens Critic Panel (Non-fatal, max 1 repair)
    await _emit("verify", "Running Dual-Lens Critic Panel (VC + Architect)...", 95)
    t_node = time.perf_counter()
    guardrail_violations = run_output_guardrails(state)
    critic_summary = DualLensCriticSummary(status="passed")

    try:
        critic_summary = await asyncio.wait_for(run_dual_lens_critic(state), timeout=agent_timeout)
        failing_node = critic_summary.repair_target
        feedback = critic_summary.repair_feedback

        if guardrail_violations and not failing_node:
            failing_node = "market_analysis"
            feedback = "; ".join(guardrail_violations)

        if failing_node:
            state.repair_history.append(
                RepairRecord(node=failing_node, reason=feedback or "Critic repair", attempt=1)
            )
            critic_summary.status = "repaired"
            critic_summary.repairs_executed = 1
            if failing_node == "market_analysis":
                state.market_analysis = await run_market_agent(state, repair_feedback=feedback)
            elif failing_node == "competitor_analysis":
                state.competitor_analysis = await run_competitor_agent(state, repair_feedback=feedback)
            elif failing_node == "product_plan":
                state.product_plan = await run_product_agent(state, repair_feedback=feedback)
            elif failing_node == "pitch":
                state.pitch = await run_pitch_agent(state, repair_feedback=feedback)
    except Exception as exc:
        critic_summary.status = "degraded"
        logger.warning("Dual-lens critic degraded (non-fatal): %s", str(exc)[:300])

    node_trace.append({
        "node": "dual_lens_critic",
        "status": critic_summary.status,
        "latency_ms": round((time.perf_counter() - t_node) * 1000, 1),
        "model": llm_gateway.fast_model,
        "detail": f"vc={critic_summary.vc_score}, arch={critic_summary.architect_score}",
    })

    # Stage 7: Persist Episodic Memory (if live) + Cache + Structured Trace
    persisted_count = 0
    if state.research_mode == "live":
        persisted_count = await episodic_memory.persist(
            norm_niche,
            state.evidence_store,
            state.market_analysis.analysis if state.market_analysis else "",
        )

    state.trace.total_latency_ms = round((time.perf_counter() - t0) * 1000, 2)

    workflow_payload = state.to_workflow_dict()
    meta_payload = {
        "request_id": state.trace.request_id,
        "cache_hit": False,
        "research_mode": state.research_mode,
        "verifier_status": critic_summary.status,
        "evidence_count": len(state.evidence_store),
        "crag": crag_meta,
        "episodic_memory": {
            "recalled_items": len(recalled),
            "persisted_items": persisted_count,
        },
        "critic_panel": {
            "status": critic_summary.status,
            "vc_score": critic_summary.vc_score,
            "architect_score": critic_summary.architect_score,
            "top_risks": critic_summary.top_risks,
            "repairs_executed": critic_summary.repairs_executed,
        },
        "node_trace": node_trace,
        "novelty": {
            "strategic_angle": chosen_angle,
            "excluded_prior_concepts": len(prior_concepts),
        },
        "repairs": [r.model_dump() for r in state.repair_history],
        "total_latency_ms": state.trace.total_latency_ms,
        "llm_calls": [c.model_dump() for c in state.trace.llm_calls],
    }

    saved_session = await repository.create_session(
        niche=cleaned_niche,
        normalized_niche=norm_niche,
        strategic_angle=chosen_angle,
        workflow=workflow_payload,
        meta=meta_payload,
        user_id=user_id,
        guest_id=guest_id,
    )
    meta_payload["session_id"] = saved_session.id

    await workflow_cache.set(cache_key, {"workflow": workflow_payload, "meta": meta_payload})
    logger.info(
        json.dumps(
            {
                "event": "workflow_completed",
                "request_id": req_id,
                "niche": norm_niche,
                "research_mode": state.research_mode,
                "crag_status": crag_meta["status"],
                "critic_status": critic_summary.status,
                "total_latency_ms": state.trace.total_latency_ms,
            }
        )
    )

    return {"workflow": workflow_payload, "meta": meta_payload}
