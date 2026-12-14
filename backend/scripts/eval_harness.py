from __future__ import annotations

import argparse
import asyncio
import statistics
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List
from unittest.mock import AsyncMock, patch

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

import app.db.database as db_mod  # noqa: E402
from app.agents.verifier_agent import DualLensCriticSummary  # noqa: E402
from app.core.orchestrator import run_verified_blackboard_dag  # noqa: E402
from app.core.state import EvidenceItem, MarketAnalysis, MarketSource, StartupIdea  # noqa: E402

GOLDEN_NICHES = [
    "AI water leak detection for smart cities",
    "Autonomous cold-chain pharma logistics",
    "Edge AI predictive maintenance for solar farms",
    "AI compliance copilot for fintech",
]


async def _run_mock_eval() -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    with tempfile.TemporaryDirectory() as tmp:
        db_mod._engine = None
        db_mod._session_factory = None
        import os

        os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{(Path(tmp) / 'eval.db').as_posix()}"
        await db_mod.init_db()

        for idx, niche in enumerate(GOLDEN_NICHES):
            t0 = time.perf_counter()

            async def fake_idea(state, *, strategic_angle="", prior_concepts=None):
                return StartupIdea(
                    startup_name=f"ForgeTest-{idx}",
                    tagline=f"Tagline for {niche}",
                    problem="Operational inefficiency",
                    solution=f"Autonomous platform ({strategic_angle})",
                    innovation="VB-DAG orchestration",
                    business_model="B2B SaaS",
                    mvp_features=["Feature A", "Feature B"],
                    tech_stack=["Python", "React"],
                    venture_score=8,
                )

            evidence = [
                EvidenceItem(
                    title="Verified Industry Report",
                    url=f"https://example.com/report-{idx}",
                    snippet="Growing market demand and competitor adoption.",
                    provider="tavily",
                )
            ]

            with (
                patch("app.core.orchestrator.run_idea_agent", side_effect=fake_idea),
                patch("app.core.orchestrator.run_market_agent", new=AsyncMock(return_value=MarketAnalysis(analysis="Grounded market growth.", sources=[MarketSource(title="Report", url=f"https://example.com/report-{idx}")]))),
                patch("app.core.orchestrator.run_competitor_agent", new=AsyncMock(return_value="Competitor gap analysis.")),
                patch("app.core.orchestrator.run_product_agent", new=AsyncMock(return_value="MVP roadmap targeting gaps.")),
                patch("app.core.orchestrator.run_pitch_agent", new=AsyncMock(return_value="High-conviction pitch.")),
                patch("app.core.orchestrator.run_dual_lens_critic", new=AsyncMock(return_value=DualLensCriticSummary(status="passed", vc_score=84, architect_score=88))),
                patch("app.services.search_router.search_router.search_queries", new=AsyncMock(return_value=(evidence, "live"))),
            ):
                res = await run_verified_blackboard_dag(niche, allow_cache=False)
                dt_ms = (time.perf_counter() - t0) * 1000
                results.append({"res": res, "latency_ms": dt_ms})
        if db_mod._engine is not None:
            await db_mod._engine.dispose()
    return results


async def _run_live_eval() -> List[Dict[str, Any]]:
    await db_mod.init_db()
    results: List[Dict[str, Any]] = []
    for niche in GOLDEN_NICHES[:2]:
        t0 = time.perf_counter()
        res = await run_verified_blackboard_dag(niche, allow_cache=False)
        dt_ms = (time.perf_counter() - t0) * 1000
        results.append({"res": res, "latency_ms": dt_ms})
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="ForgeMind X Golden-Set Eval Harness")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    args = parser.parse_args()

    runs = asyncio.run(_run_mock_eval() if args.mode == "mock" else _run_live_eval())
    total = len(runs)
    required_keys = {"startup_idea", "market_analysis", "competitor_analysis", "product_plan", "pitch"}

    schema_ok = 0
    zero_swot = 0
    grounded = 0
    critic_ok = 0
    names = set()
    latencies: List[float] = []

    for item in runs:
        wf = item["res"]["workflow"]
        meta = item["res"]["meta"]
        latencies.append(item["latency_ms"])

        if set(wf.keys()) == required_keys and wf["startup_idea"].get("startup_name"):
            schema_ok += 1
            names.add(wf["startup_idea"]["startup_name"])
        if "swot" not in str(wf).lower():
            zero_swot += 1
        if meta.get("research_mode") == "live" and len(wf["market_analysis"].get("sources", [])) > 0:
            grounded += 1
        elif meta.get("research_mode") == "degraded":
            grounded += 1
        if meta.get("critic_panel", {}).get("status") in ("passed", "repaired"):
            critic_ok += 1

    p50 = statistics.median(latencies)
    p95 = max(latencies)

    print("=== ForgeMind X Eval Scorecard ===")
    print(f"Mode:                {args.mode}")
    print(f"Schema Validity:     {schema_ok}/{total} ({100 * schema_ok / total:.0f}%)")
    print(f"Zero-SWOT:           {zero_swot}/{total} ({100 * zero_swot / total:.0f}%)")
    print(f"Citation Grounding:  {grounded}/{total} ({100 * grounded / total:.0f}%)")
    print(f"Non-Repetition:      {len(names)}/{total} ({100 * len(names) / total:.0f}%)")
    print(f"Critic Pass Rate:    {critic_ok}/{total} ({100 * critic_ok / total:.0f}%)")
    print(f"Latency P50 / P95:   {p50:.1f}ms / {p95:.1f}ms")

    return 0 if (schema_ok == total and zero_swot == total) else 1


if __name__ == "__main__":
    sys.exit(main())
