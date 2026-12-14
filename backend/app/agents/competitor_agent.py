from __future__ import annotations

import asyncio
from app.core.llm_gateway import llm_gateway
from app.core.state import WorkflowState


async def run_competitor_agent(
    state: WorkflowState, repair_feedback: str = ""
) -> str:
    idea = state.startup_idea
    startup_ctx = f"{idea.startup_name}: {idea.solution}" if idea else state.niche
    evidence_block = "\n".join(
        f"- {e.title} ({e.url}): {e.snippet[:200]}"
        for e in state.evidence_store[:5]
    ) or "No live web results available; clearly label competitive landscape as [AI Assumption]."

    repair_note = f"\n\nVERIFIER REPAIR FEEDBACK (MUST FIX): {repair_feedback}" if repair_feedback else ""

    prompt = f"""Analyze competitors for: {startup_ctx} (Niche: {state.niche})

Web Intelligence:
{evidence_block}

Do NOT include any SWOT analysis.
Give:
1. Top competitors
2. Their strengths
3. Weaknesses
4. Market gaps
5. Differentiation opportunities

Keep response concise under 350 words.{repair_note}"""

    return await llm_gateway.complete_text(
        node="competitor_agent",
        messages=[
            {
                "role": "system",
                "content": "You are a startup competitor research expert.",
            },
            {"role": "user", "content": prompt},
        ],
        tier="fast",
        temperature=0.45,
        max_tokens=550,
        traces=state.trace.llm_calls,
    )


def competitor_analysis(niche: str) -> str:
    """Legacy compatibility wrapper."""
    state = WorkflowState(niche=niche)
    return asyncio.run(run_competitor_agent(state))
