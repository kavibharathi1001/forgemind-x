from __future__ import annotations

import asyncio
from app.core.llm_gateway import llm_gateway
from app.core.state import WorkflowState


async def run_product_agent(
    state: WorkflowState, repair_feedback: str = ""
) -> str:
    idea = state.startup_idea
    market_ctx = state.market_analysis.analysis[:500] if state.market_analysis else ""
    competitor_ctx = (state.competitor_analysis or "")[:600]
    repair_note = f"\n\nVERIFIER REPAIR FEEDBACK (MUST FIX): {repair_feedback}" if repair_feedback else ""

    prompt = f"""Create an MVP product plan for: {idea.startup_name if idea else state.niche}
Solution: {idea.solution if idea else state.niche}

Market Context:
{market_ctx}

Competitor Gaps to Target:
{competitor_ctx}

Do NOT include any SWOT analysis.
Include:
- Core MVP features (prioritized, directly addressing competitor gaps)
- Recommended tech stack
- User flow
- Monetization strategy

Keep under 400 words.{repair_note}"""

    return await llm_gateway.complete_text(
        node="product_agent",
        messages=[
            {
                "role": "system",
                "content": "You are a pragmatic startup CTO and product architect.",
            },
            {"role": "user", "content": prompt},
        ],
        tier="primary",
        temperature=0.45,
        max_tokens=650,
        traces=state.trace.llm_calls,
    )


def product_plan(niche: str) -> str:
    """Legacy compatibility wrapper."""
    state = WorkflowState(niche=niche)
    return asyncio.run(run_product_agent(state))
