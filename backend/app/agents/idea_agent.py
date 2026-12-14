from __future__ import annotations

import asyncio
from typing import List, Optional, Tuple

from app.core.llm_gateway import llm_gateway
from app.core.state import StartupIdea, WorkflowState

STRATEGIC_LENSES: List[str] = [
    "Vertical B2B Workflow Automation",
    "Developer & API Infrastructure",
    "AI-Native Marketplace",
    "Compliance & Risk Copilot",
    "Mobile-First Micro-SaaS",
    "Data Network-Effect Platform",
    "Autonomous Operations Agent",
    "Creator / Prosumer Tooling",
]


def pick_strategic_angle(
    requested_angle: Optional[str],
    prior_concepts: List[Tuple[str, str, str]],
) -> str:
    """Pick a requested lens or rotate to an unused lens for this niche."""
    if requested_angle and requested_angle.strip() and requested_angle.strip().lower() != "auto":
        return requested_angle.strip()

    used_angles = {angle for _, angle, _ in prior_concepts}
    for lens in STRATEGIC_LENSES:
        if lens not in used_angles:
            return lens
    return STRATEGIC_LENSES[len(prior_concepts) % len(STRATEGIC_LENSES)]


async def run_idea_agent(
    state: WorkflowState,
    *,
    strategic_angle: str = "Vertical B2B Workflow Automation",
    prior_concepts: Optional[List[Tuple[str, str, str]]] = None,
) -> StartupIdea:
    prior = prior_concepts or []
    exclusion_block = ""
    if prior:
        lines = [
            f"- {name} ({angle}): {sol}"
            for name, angle, sol in prior
        ]
        exclusion_block = (
            "\n\nANTI-REPETITION EXCLUSION LIST (MANDATORY):\n"
            "You MUST invent a completely different startup concept, name, customer wedge, and revenue mechanic.\n"
            "Do NOT reuse or lightly rename any of these prior concepts:\n"
            + "\n".join(lines)
        )

    prompt = f"""Generate a UNIQUE, venture-scalable AI startup idea for the niche below using the Strategic Lens: "{strategic_angle}".
Avoid generic AI SaaS ideas. Focus on modern AI trends (AI agents, autonomous systems, edge AI, digital twins, explainable AI).
Do NOT include any SWOT analysis.{exclusion_block}

Return STRICT JSON only matching this schema:
{{
  "startup_name": "",
  "tagline": "",
  "problem": "",
  "solution": "",
  "innovation": "",
  "target_users": [],
  "business_model": "",
  "tech_stack": [],
  "mvp_features": [],
  "go_to_market": "",
  "venture_score": 8
}}

Note: venture_score must be an integer from 1 to 10.
NICHE: {state.niche}"""

    return await llm_gateway.complete_json(
        node="idea_agent",
        messages=[
            {
                "role": "system",
                "content": "You are a world-class startup strategist. Output valid JSON only.",
            },
            {"role": "user", "content": prompt},
        ],
        schema=StartupIdea,
        tier="primary",
        temperature=0.85,
        max_tokens=800,
        traces=state.trace.llm_calls,
    )


def startup_idea(niche: str) -> dict:
    """Legacy compatibility wrapper."""
    state = WorkflowState(niche=niche)
    res = asyncio.run(run_idea_agent(state))
    return res.model_dump()
