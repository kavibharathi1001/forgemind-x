from __future__ import annotations

import asyncio
from app.core.llm_gateway import llm_gateway
from app.core.state import WorkflowState


async def run_pitch_agent(
    state: WorkflowState, repair_feedback: str = ""
) -> str:
    idea = state.startup_idea
    market_ctx = state.market_analysis.analysis[:400] if state.market_analysis else ""
    competitor_ctx = (state.competitor_analysis or "")[:350]
    product_ctx = (state.product_plan or "")[:400]
    repair_note = f"\n\nVERIFIER REPAIR FEEDBACK (MUST FIX): {repair_feedback}" if repair_feedback else ""

    prompt = f"""Create a punchy, high-conviction startup investor pitch.

Startup Name: {idea.startup_name if idea else 'ForgeMind Startup'}
Tagline: {idea.tagline if idea else ''}
Problem: {idea.problem if idea else ''}
Solution: {idea.solution if idea else ''}
Innovation: {idea.innovation if idea else ''}
Market Context: {market_ctx}
Competitor Edge: {competitor_ctx}
Product Plan: {product_ctx}

Do NOT include any SWOT analysis.
Include:
- Short investor pitch (hook + traction/value)
- Future vision
- Funding appeal

Keep under 250 words.{repair_note}"""

    return await llm_gateway.complete_text(
        node="pitch_generator",
        messages=[
            {
                "role": "system",
                "content": "You are a YC-caliber startup pitch writer.",
            },
            {"role": "user", "content": prompt},
        ],
        tier="primary",
        temperature=0.65,
        max_tokens=450,
        traces=state.trace.llm_calls,
    )


def generate_pitch(startup: dict) -> str:
    """Legacy compatibility wrapper."""
    from app.core.state import StartupIdea

    state = WorkflowState(niche=startup.get("startup_name", "startup"))
    state.startup_idea = StartupIdea(
        startup_name=startup.get("startup_name", "ForgeMind Startup"),
        tagline=startup.get("tagline", ""),
        problem=startup.get("problem", ""),
        solution=startup.get("solution", ""),
        innovation=startup.get("innovation", ""),
        business_model=startup.get("business_model", "B2B SaaS"),
    )
    return asyncio.run(run_pitch_agent(state))
