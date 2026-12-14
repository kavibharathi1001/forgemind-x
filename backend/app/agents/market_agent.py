from __future__ import annotations

import asyncio
from app.core.llm_gateway import llm_gateway
from app.core.state import MarketAnalysis, MarketSource, WorkflowState


async def run_market_agent(
    state: WorkflowState, repair_feedback: str = ""
) -> MarketAnalysis:
    idea = state.startup_idea
    startup_ctx = f"{idea.startup_name}: {idea.solution}" if idea else state.niche

    if state.evidence_store:
        formatted_chunks = [
            f"[{e.provider.upper()}] {e.title}\nURL: {e.url}\nSNIPPET: {e.snippet}"
            for e in state.evidence_store[:6]
        ]
        evidence_block = "\n---\n".join(formatted_chunks)
        grounding_rule = (
            "Cite ONLY facts from the verified sources above. "
            "Tag any unverified extrapolation explicitly as [AI Assumption]."
        )
    else:
        evidence_block = "No live web search results available (degraded research mode)."
        grounding_rule = (
            "CRITICAL: No live web sources are available. DO NOT invent TAM/SAM/SOM dollar figures, "
            "market share percentages, or fake URLs. Clearly label qualitative insights as [AI Assumption]."
        )

    repair_note = f"\n\nVERIFIER REPAIR FEEDBACK (MUST FIX): {repair_feedback}" if repair_feedback else ""

    prompt = f"""Analyze the market for: {startup_ctx} (Niche: {state.niche})

Verified Web Intelligence:
{evidence_block}

{grounding_rule}
Do NOT include any SWOT analysis.

Provide a concise, high-signal breakdown covering:
- Market Size & Growth
- Key Trends
- Opportunities
- Risks & Emerging Tech

Keep under 450 words.{repair_note}"""

    analysis_text = await llm_gateway.complete_text(
        node="market_agent",
        messages=[
            {
                "role": "system",
                "content": "You are an expert startup market intelligence analyst.",
            },
            {"role": "user", "content": prompt},
        ],
        tier="primary",
        temperature=0.35,
        max_tokens=700,
        traces=state.trace.llm_calls,
    )

    sources = [
        MarketSource(title=e.title, url=e.url)
        for e in state.evidence_store[:6]
        if e.url
    ]
    return MarketAnalysis(analysis=analysis_text.strip(), sources=sources)


def market_analysis(niche: str) -> dict:
    """Legacy compatibility wrapper."""
    state = WorkflowState(niche=niche)
    res = asyncio.run(run_market_agent(state))
    return res.model_dump()
