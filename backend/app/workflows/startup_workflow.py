from __future__ import annotations

from typing import Any, Dict, Optional

from app.core.orchestrator import run_verified_blackboard_dag


async def run_startup_workflow(
    niche: str,
    request_id: str = "",
    angle: Optional[str] = None,
    allow_cache: bool = False,
    user_id: Optional[str] = None,
    guest_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Run the Verified Blackboard DAG workflow and return {workflow, meta}."""
    return await run_verified_blackboard_dag(
        niche,
        request_id=request_id,
        angle=angle,
        allow_cache=allow_cache,
        user_id=user_id,
        guest_id=guest_id,
    )
