from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class EvidenceItem(BaseModel):
    title: str
    url: str
    snippet: str = ""
    provider: str = "unknown"
    provenance: Literal["verified", "ai_assumption"] = "verified"


class StartupIdea(BaseModel):
    startup_name: str
    tagline: str
    problem: str
    solution: str
    innovation: str
    target_users: List[str] = Field(default_factory=list)
    business_model: str
    tech_stack: List[str] = Field(default_factory=list)
    mvp_features: List[str] = Field(default_factory=list)
    go_to_market: str = ""
    venture_score: int = 75


class MarketSource(BaseModel):
    title: str
    url: str


class MarketAnalysis(BaseModel):
    analysis: str
    sources: List[MarketSource] = Field(default_factory=list)


class LLMCallTrace(BaseModel):
    node: str
    model: str
    tier: Literal["fast", "primary"]
    latency_ms: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    retries: int = 0


class RepairRecord(BaseModel):
    node: str
    reason: str
    attempt: int = 1


class TraceMetrics(BaseModel):
    request_id: str = ""
    cache_hit: bool = False
    total_latency_ms: float = 0.0
    llm_calls: List[LLMCallTrace] = Field(default_factory=list)


class WorkflowState(BaseModel):
    niche: str
    normalized_niche: str = ""
    evidence_store: List[EvidenceItem] = Field(default_factory=list)
    research_mode: Literal["live", "degraded"] = "degraded"
    startup_idea: Optional[StartupIdea] = None
    market_analysis: Optional[MarketAnalysis] = None
    competitor_analysis: Optional[str] = None
    product_plan: Optional[str] = None
    pitch: Optional[str] = None
    repair_history: List[RepairRecord] = Field(default_factory=list)
    trace: TraceMetrics = Field(default_factory=TraceMetrics)

    def to_workflow_dict(self) -> Dict[str, Any]:
        """Return the exact 5-key workflow payload expected by the frontend."""
        return {
            "startup_idea": self.startup_idea.model_dump() if self.startup_idea else {},
            "market_analysis": self.market_analysis.model_dump()
            if self.market_analysis
            else {"analysis": "", "sources": []},
            "competitor_analysis": self.competitor_analysis or "",
            "product_plan": self.product_plan or "",
            "pitch": self.pitch or "",
        }
