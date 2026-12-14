from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Set, Tuple
from urllib.parse import urlparse

from pydantic import BaseModel, Field

from app.core.llm_gateway import llm_gateway
from app.core.state import EvidenceItem, LLMCallTrace, StartupIdea
from app.services.search_router import search_router


class CRAGRewritePlan(BaseModel):
    queries: List[str] = Field(default_factory=list)


def _tokenize(text: str) -> Set[str]:
    return {w for w in re.findall(r"[a-z0-9]{3,}", (text or "").lower())}


def evaluate_evidence_coverage(
    niche: str,
    idea: StartupIdea | None,
    evidence: List[EvidenceItem],
) -> Tuple[float, str]:
    """
    Deterministic CRAG coverage score (0.0 - 1.0) across:
    - Market signals & keyword overlap
    - Competitor signals
    - Unique domains & snippet quality
    """
    if not evidence:
        return 0.0, "thin"

    niche_tokens = _tokenize(niche)
    if idea:
        niche_tokens |= _tokenize(idea.startup_name)

    market_terms = {"market", "growth", "size", "trend", "demand", "revenue", "adoption", "industry"}
    competitor_terms = {"competitor", "alternative", "vs", "platform", "vendor", "leader", "startup"}

    domains: Set[str] = set()
    market_hits = 0
    competitor_hits = 0
    keyword_hits = 0
    good_snippets = 0

    for item in evidence:
        try:
            host = urlparse(item.url).hostname or ""
            if host:
                domains.add(host.lower().removeprefix("www."))
        except Exception:
            pass

        blob_tokens = _tokenize(f"{item.title} {item.snippet}")
        if blob_tokens & market_terms:
            market_hits += 1
        if blob_tokens & competitor_terms:
            competitor_hits += 1
        if niche_tokens and (blob_tokens & niche_tokens):
            keyword_hits += 1
        if len((item.snippet or "").strip()) >= 60:
            good_snippets += 1

    count_score = min(1.0, len(evidence) / 5.0) * 0.30
    domain_score = min(1.0, len(domains) / 3.0) * 0.20
    market_score = min(1.0, market_hits / 2.0) * 0.20
    competitor_score = min(1.0, competitor_hits / 2.0) * 0.15
    quality_score = min(1.0, (keyword_hits + good_snippets) / max(2, len(evidence))) * 0.15

    score = round(min(1.0, count_score + domain_score + market_score + competitor_score + quality_score), 2)
    classification = "sufficient" if (score >= 0.55 and len(evidence) >= 3) else "thin"
    return score, classification


async def run_crag_loop(
    *,
    niche: str,
    idea: StartupIdea | None,
    evidence: List[EvidenceItem],
    research_mode: str,
    traces: List[LLMCallTrace],
) -> Tuple[List[EvidenceItem], str, Dict[str, Any]]:
    """
    Corrective RAG (CRAG) loop:
    1. Evaluate initial evidence coverage.
    2. If 'thin' and research_mode == 'live', rewrite 2 sharper queries (1 hop max) and merge.
    """
    initial_count = len(evidence)
    score, classification = evaluate_evidence_coverage(niche, idea, evidence)

    if research_mode != "live":
        return evidence, research_mode, {
            "status": "degraded",
            "initial_count": initial_count,
            "final_count": initial_count,
            "corrective_hop_used": False,
            "coverage_score": score,
        }

    if classification == "sufficient":
        return evidence, research_mode, {
            "status": "sufficient",
            "initial_count": initial_count,
            "final_count": initial_count,
            "corrective_hop_used": False,
            "coverage_score": score,
        }

    # Thin live evidence -> 1 bounded corrective rewrite hop
    rewritten_queries: List[str] = []
    try:
        prompt = (
            f"Initial web search for '{niche}' returned thin coverage (score={score}).\n"
            f"Startup concept: {idea.startup_name if idea else niche} - {idea.solution if idea else ''}\n"
            f"Write 2 sharper search queries targeting missing market growth data and direct competitors.\n"
            f'Return JSON: {{"queries": ["query 1", "query 2"]}}'
        )
        raw = await llm_gateway.complete_text(
            node="crag_query_rewriter",
            messages=[
                {"role": "system", "content": "Output valid JSON only."},
                {"role": "user", "content": prompt},
            ],
            tier="fast",
            temperature=0.2,
            max_tokens=200,
            traces=traces,
        )
        cleaned = raw.strip()
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            parsed = CRAGRewritePlan.model_validate(json.loads(cleaned[start : end + 1]))
            rewritten_queries = [q.strip() for q in parsed.queries if q.strip()][:2]
    except Exception:
        rewritten_queries = []

    if not rewritten_queries:
        rewritten_queries = [
            f"{niche} market size competitors",
            f"{niche} industry startups alternatives",
        ]

    extra_items, extra_mode = await search_router.search_queries(rewritten_queries, max_results_per_query=3)
    seen_urls = {e.url for e in evidence}
    merged = list(evidence)
    for item in extra_items:
        if item.url not in seen_urls:
            seen_urls.add(item.url)
            merged.append(item)

    final_score, _ = evaluate_evidence_coverage(niche, idea, merged)
    final_mode = "live" if (research_mode == "live" or extra_mode == "live") else "degraded"

    return merged, final_mode, {
        "status": "corrected",
        "initial_count": initial_count,
        "final_count": len(merged),
        "corrective_hop_used": True,
        "coverage_score": final_score,
    }
