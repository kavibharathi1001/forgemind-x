from __future__ import annotations

from typing import Any, Dict, List

from app.core.llm_gateway import llm_gateway


async def run_founder_copilot(
    *,
    workflow: Dict[str, Any],
    history: List[Dict[str, Any]],
    user_message: str,
) -> str:
    """Context-aware AI Founder Copilot grounded in the saved startup blueprint."""
    idea = workflow.get("startup_idea") or {}
    market = workflow.get("market_analysis") or {}
    competitor = str(workflow.get("competitor_analysis") or "")[:900]
    product = str(workflow.get("product_plan") or "")[:900]
    pitch = str(workflow.get("pitch") or "")[:600]

    sources = market.get("sources") or []
    source_urls = [s.get("url") for s in sources[:5] if s.get("url")]

    system_prompt = (
        "You are ForgeMind X Founder Copilot — a pragmatic, YC-caliber startup advisor.\n"
        "Answer concisely with actionable, high-signal advice grounded in the startup blueprint below.\n"
        "Do NOT include SWOT analysis. Do NOT invent TAM/SAM/SOM numbers or fake URLs.\n\n"
        f"STARTUP: {idea.get('startup_name', '')} — {idea.get('tagline', '')}\n"
        f"PROBLEM: {idea.get('problem', '')}\n"
        f"SOLUTION: {idea.get('solution', '')}\n"
        f"BUSINESS MODEL: {idea.get('business_model', '')}\n"
        f"MARKET ANALYSIS: {str(market.get('analysis', ''))[:900]}\n"
        f"VERIFIED SOURCES: {source_urls if source_urls else 'None (AI synthesis)'}\n"
        f"COMPETITOR LANDSCAPE: {competitor}\n"
        f"PRODUCT PLAN: {product}\n"
        f"PITCH: {pitch}"
    )

    messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for msg in history[-10:]:
        role = msg.get("role", "user")
        if role in ("user", "assistant"):
            messages.append({"role": role, "content": str(msg.get("content", ""))})
    messages.append({"role": "user", "content": user_message})

    return await llm_gateway.complete_text(
        node="founder_copilot",
        messages=messages,
        tier="primary",
        temperature=0.35,
        max_tokens=700,
    )
