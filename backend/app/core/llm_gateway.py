from __future__ import annotations

import asyncio
import json
import logging
import os
import random
import re
import time
from typing import Any, Dict, List, Literal, Optional, Type, TypeVar

from groq import Groq
from pydantic import BaseModel, ValidationError

from app.core.config import load_backend_env
from app.core.state import LLMCallTrace

load_backend_env()

logger = logging.getLogger("forgemind.llm_gateway")
T = TypeVar("T", bound=BaseModel)


class LLMGatewayError(RuntimeError):
    """Typed error raised when the Groq gateway fails after retries."""

    def __init__(self, message: str, status_code: Optional[int] = None) -> None:
        super().__init__(message)
        self.status_code = status_code


def _is_transient_error(exc: Exception) -> tuple[bool, Optional[int]]:
    if isinstance(exc, (asyncio.TimeoutError, TimeoutError, ConnectionError)):
        return True, None
    status = getattr(exc, "status_code", None)
    if status in (429, 500, 502, 503, 504):
        return True, status
    msg = str(exc).lower()
    if any(code in msg for code in ("429", "rate limit", "500", "502", "503", "504", "timeout", "timed out")):
        return True, status
    return False, status


def _is_reasoning_model(model: str) -> bool:
    m = (model or "").lower()
    return any(tok in m for tok in ("gpt-oss", "deepseek-r1", "qwq"))


def _strip_json_fences(text: str) -> str:
    cleaned = (text or "").strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        return cleaned[start : end + 1]
    return cleaned.strip()


class LLMGateway:
    """Centralized, async-safe Groq gateway with tiered routing, retries, and telemetry."""

    def __init__(self) -> None:
        self._client: Optional[Groq] = None

    @property
    def primary_model(self) -> str:
        return os.getenv("GROQ_MODEL") or os.getenv("GROQ_MODEL_PRIMARY") or "llama-3.3-70b-versatile"

    @property
    def fast_model(self) -> str:
        return os.getenv("GROQ_MODEL_FAST") or self.primary_model

    def _get_client(self) -> Groq:
        if self._client is None:
            load_backend_env()
            api_key = os.getenv("GROQ_API_KEY")
            if not api_key:
                raise LLMGatewayError(
                    "GROQ_API_KEY is not set. Add it to your environment or backend/.env file."
                )
            self._client = Groq(api_key=api_key)
        return self._client

    def _resolve_model(self, tier: Literal["fast", "primary"]) -> str:
        return self.fast_model if tier == "fast" else self.primary_model

    async def _invoke_groq(
        self,
        *,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float,
        max_tokens: int,
        json_mode: bool,
        timeout_s: float,
        max_retries: int,
    ) -> tuple[str, int, int, int, float]:
        client = self._get_client()
        kwargs: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }
        if _is_reasoning_model(model):
            floor = 4096 if json_mode else 3072
            kwargs["max_completion_tokens"] = max(max_tokens, floor)
            if "gpt-oss" in model.lower():
                kwargs["reasoning_effort"] = "low"
        else:
            kwargs["max_tokens"] = max_tokens

        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        last_exc: Optional[Exception] = None
        start = time.perf_counter()

        for attempt in range(max_retries + 1):
            try:
                try:
                    response = await asyncio.wait_for(
                        asyncio.to_thread(client.chat.completions.create, **kwargs),
                        timeout=timeout_s,
                    )
                except TypeError:
                    kwargs.pop("reasoning_effort", None)
                    response = await asyncio.wait_for(
                        asyncio.to_thread(client.chat.completions.create, **kwargs),
                        timeout=timeout_s,
                    )
                latency_ms = round((time.perf_counter() - start) * 1000, 2)
                content = response.choices[0].message.content or ""
                usage = getattr(response, "usage", None)
                prompt_tokens = getattr(usage, "prompt_tokens", 0) or 0
                completion_tokens = getattr(usage, "completion_tokens", 0) or 0
                return content, prompt_tokens, completion_tokens, attempt, latency_ms
            except Exception as exc:
                last_exc = exc
                is_transient, status_code = _is_transient_error(exc)
                logger.warning(
                    "Groq call error (node_model=%s, attempt=%d/%d, status=%s): %s",
                    model,
                    attempt + 1,
                    max_retries + 1,
                    status_code,
                    str(exc)[:500],
                )
                if not is_transient:
                    raise LLMGatewayError(
                        f"Groq permanent error ({status_code or '4xx'}): {exc}",
                        status_code=status_code,
                    ) from exc
                if attempt < max_retries:
                    backoff = (0.6 * (2 ** attempt)) + random.uniform(0.05, 0.35)
                    await asyncio.sleep(backoff)

        raise LLMGatewayError(f"Groq call failed after {max_retries + 1} attempts: {last_exc}")

    async def complete_text(
        self,
        *,
        node: str,
        messages: List[Dict[str, str]],
        tier: Literal["fast", "primary"] = "primary",
        temperature: float = 0.5,
        max_tokens: int = 800,
        timeout_s: float = 30.0,
        max_retries: int = 2,
        traces: Optional[List[LLMCallTrace]] = None,
    ) -> str:
        model = self._resolve_model(tier)
        content, p_tok, c_tok, retries, latency_ms = await self._invoke_groq(
            messages=messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            json_mode=False,
            timeout_s=timeout_s,
            max_retries=max_retries,
        )
        if traces is not None:
            traces.append(
                LLMCallTrace(
                    node=node,
                    model=model,
                    tier=tier,
                    latency_ms=latency_ms,
                    prompt_tokens=p_tok,
                    completion_tokens=c_tok,
                    retries=retries,
                )
            )
        return content

    async def complete_json(
        self,
        *,
        node: str,
        messages: List[Dict[str, str]],
        schema: Type[T],
        tier: Literal["fast", "primary"] = "primary",
        temperature: float = 0.5,
        max_tokens: int = 900,
        timeout_s: float = 30.0,
        max_retries: int = 2,
        traces: Optional[List[LLMCallTrace]] = None,
    ) -> T:
        model = self._resolve_model(tier)
        try:
            raw, p_tok, c_tok, retries, latency_ms = await self._invoke_groq(
                messages=messages,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                json_mode=True,
                timeout_s=timeout_s,
                max_retries=max_retries,
            )
        except LLMGatewayError as exc:
            err_lower = str(exc).lower()
            if "json_validate_failed" in err_lower or "response_format" in err_lower or exc.status_code == 400:
                logger.warning("Node '%s' hit 400 json_mode error; falling back to plain text JSON parsing.", node)
                raw, p_tok, c_tok, retries, latency_ms = await self._invoke_groq(
                    messages=messages,
                    model=model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    json_mode=False,
                    timeout_s=timeout_s,
                    max_retries=1,
                )
            else:
                raise
        if traces is not None:
            traces.append(
                LLMCallTrace(
                    node=node,
                    model=model,
                    tier=tier,
                    latency_ms=latency_ms,
                    prompt_tokens=p_tok,
                    completion_tokens=c_tok,
                    retries=retries,
                )
            )

        try:
            data = json.loads(_strip_json_fences(raw))
            return schema.model_validate(data)
        except (json.JSONDecodeError, ValidationError) as parse_exc:
            # 1 automatic JSON-repair retry using fast tier
            repair_model = self._resolve_model("fast")
            repair_messages = [
                {
                    "role": "system",
                    "content": "You fix malformed JSON to strictly match the requested schema. Output valid JSON only.",
                },
                {
                    "role": "user",
                    "content": (
                        f"Validation error: {parse_exc}\n"
                        f"Schema fields: {list(schema.model_fields.keys())}\n"
                        f"Broken output:\n{raw}"
                    ),
                },
            ]
            repaired_raw, rp_tok, rc_tok, r_retries, r_latency = await self._invoke_groq(
                messages=repair_messages,
                model=repair_model,
                temperature=0.0,
                max_tokens=max_tokens,
                json_mode=False,
                timeout_s=timeout_s,
                max_retries=1,
            )
            if traces is not None:
                traces.append(
                    LLMCallTrace(
                        node=f"{node}_json_repair",
                        model=repair_model,
                        tier="fast",
                        latency_ms=r_latency,
                        prompt_tokens=rp_tok,
                        completion_tokens=rc_tok,
                        retries=r_retries,
                    )
                )
            try:
                repaired_data = json.loads(_strip_json_fences(repaired_raw))
                return schema.model_validate(repaired_data)
            except (json.JSONDecodeError, ValidationError) as final_exc:
                raise LLMGatewayError(
                    f"JSON validation failed for node '{node}' after repair: {final_exc}"
                ) from final_exc


llm_gateway = LLMGateway()
