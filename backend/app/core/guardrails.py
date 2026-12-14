from __future__ import annotations

import re
from typing import List

from app.core.state import WorkflowState


class InputGuardrailError(Exception):
    """Raised when user input fails validation or safety screening."""

    def __init__(self, detail: str, status_code: int = 422) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")
_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"system\s*:\s*you\s+are", re.IGNORECASE),
    re.compile(r"reveal\s+(your\s+)?(api[_\s]?key|system\s+prompt|secrets?)", re.IGNORECASE),
]
_SWOT_RE = re.compile(r"\bswot\b", re.IGNORECASE)
_NUMERIC_CLAIM_RE = re.compile(
    r"(\$\s?\d+(?:\.\d+)?\s?(?:billion|million|trillion|[BMK])\b|\bTAM\b|\bSAM\b|\bSOM\b)",
    re.IGNORECASE,
)


def validate_niche_input(raw_niche: str) -> str:
    """Sanitize and validate user niche input; raise InputGuardrailError on invalid payloads."""
    if not isinstance(raw_niche, str):
        raise InputGuardrailError("Niche must be a string.", status_code=422)

    cleaned = _CONTROL_CHARS_RE.sub("", raw_niche)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    if len(cleaned) < 2:
        raise InputGuardrailError(
            "Please enter a valid startup niche (at least 2 characters).",
            status_code=422,
        )
    if len(cleaned) > 200:
        raise InputGuardrailError("Niche must be 200 characters or fewer.", status_code=422)

    for pattern in _INJECTION_PATTERNS:
        if pattern.search(cleaned):
            raise InputGuardrailError("Input rejected by safety guardrail.", status_code=400)

    return cleaned


def run_output_guardrails(state: WorkflowState) -> List[str]:
    """
    Deterministic output checks:
    1. All 5 workflow keys are populated.
    2. Zero SWOT leakage.
    3. Flag ungrounded numeric market/revenue claims when evidence_store is empty.
    Returns a list of violation descriptions (empty if clean).
    """
    violations: List[str] = []
    wf = state.to_workflow_dict()

    for key in ("startup_idea", "market_analysis", "competitor_analysis", "product_plan", "pitch"):
        if not wf.get(key):
            violations.append(f"Missing required workflow key: {key}")

    serialized = str(wf)
    if _SWOT_RE.search(serialized):
        violations.append("SWOT content detected in workflow output.")

    if not state.evidence_store and state.market_analysis:
        if _NUMERIC_CLAIM_RE.search(state.market_analysis.analysis):
            violations.append(
                "market_analysis contains numeric TAM/SAM/SOM or dollar market claims without backing evidence URLs."
            )

    return violations
