from __future__ import annotations

import asyncio
import os
import time
from typing import Dict, List, Literal, Optional, Tuple
import httpx

from app.core.state import EvidenceItem


class CircuitBreaker:
    """Per-provider circuit breaker with automatic cooldown recovery."""

    def __init__(self, failure_threshold: int = 2, cooldown_seconds: float = 120.0) -> None:
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self._failures: int = 0
        self._opened_at: Optional[float] = None

    @property
    def is_open(self) -> bool:
        if self._opened_at is None:
            return False
        if (time.monotonic() - self._opened_at) >= self.cooldown_seconds:
            # Half-open / auto-recover
            self._opened_at = None
            self._failures = 0
            return False
        return True

    def record_success(self) -> None:
        self._failures = 0
        self._opened_at = None

    def record_failure(self) -> None:
        self._failures += 1
        if self._failures >= self.failure_threshold:
            self._opened_at = time.monotonic()

    def status(self) -> str:
        return "open" if self.is_open else "closed"


class SearchRouter:
    """Pluggable, circuit-broken web search router: Tavily -> Brave -> Serper -> optional DDG."""

    def __init__(self) -> None:
        self._breakers: Dict[str, CircuitBreaker] = {
            "tavily": CircuitBreaker(),
            "brave": CircuitBreaker(),
            "serper": CircuitBreaker(),
            "duckduckgo": CircuitBreaker(),
        }

    def get_circuit_states(self) -> Dict[str, str]:
        return {name: cb.status() for name, cb in self._breakers.items()}

    def _configured_providers(self) -> List[str]:
        providers: List[str] = []
        if os.getenv("TAVILY_API_KEY"):
            providers.append("tavily")
        if os.getenv("BRAVE_API_KEY"):
            providers.append("brave")
        if os.getenv("SERPER_API_KEY"):
            providers.append("serper")
        if os.getenv("ENABLE_DDG_FALLBACK", "false").lower() == "true":
            providers.append("duckduckgo")
        return providers

    async def _search_tavily(self, query: str, max_results: int) -> List[EvidenceItem]:
        api_key = os.getenv("TAVILY_API_KEY", "")
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": api_key,
                    "query": query,
                    "search_depth": "basic",
                    "max_results": max_results,
                },
            )
            resp.raise_for_status()
            data = resp.json()
        return [
            EvidenceItem(
                title=r.get("title", "") or r.get("url", ""),
                url=r.get("url", ""),
                snippet=(r.get("content", "") or "")[:400],
                provider="tavily",
                provenance="verified",
            )
            for r in data.get("results", [])
            if r.get("url")
        ]

    async def _search_brave(self, query: str, max_results: int) -> List[EvidenceItem]:
        api_key = os.getenv("BRAVE_API_KEY", "")
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                "https://api.search.brave.com/res/v1/web/search",
                headers={"X-Subscription-Token": api_key, "Accept": "application/json"},
                params={"q": query, "count": max_results},
            )
            resp.raise_for_status()
            data = resp.json()
        results = data.get("web", {}).get("results", [])
        return [
            EvidenceItem(
                title=r.get("title", "") or r.get("url", ""),
                url=r.get("url", ""),
                snippet=(r.get("description", "") or "")[:400],
                provider="brave",
                provenance="verified",
            )
            for r in results
            if r.get("url")
        ]

    async def _search_serper(self, query: str, max_results: int) -> List[EvidenceItem]:
        api_key = os.getenv("SERPER_API_KEY", "")
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                "https://google.serper.dev/search",
                headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
                json={"q": query, "num": max_results},
            )
            resp.raise_for_status()
            data = resp.json()
        return [
            EvidenceItem(
                title=r.get("title", "") or r.get("link", ""),
                url=r.get("link", ""),
                snippet=(r.get("snippet", "") or "")[:400],
                provider="serper",
                provenance="verified",
            )
            for r in data.get("organic", [])
            if r.get("link")
        ]

    async def _search_ddg(self, query: str, max_results: int) -> List[EvidenceItem]:
        try:
            from duckduckgo_search import DDGS  # type: ignore
        except ImportError as exc:
            raise RuntimeError("duckduckgo_search not installed") from exc

        def _run_ddg() -> List[EvidenceItem]:
            items: List[EvidenceItem] = []
            with DDGS() as ddgs:
                for r in ddgs.text(query, max_results=max_results):
                    url = r.get("href", "")
                    if url:
                        items.append(
                            EvidenceItem(
                                title=r.get("title", "") or url,
                                url=url,
                                snippet=(r.get("body", "") or "")[:400],
                                provider="duckduckgo",
                                provenance="verified",
                            )
                        )
            return items

        return await asyncio.to_thread(_run_ddg)

    async def search_queries(
        self, queries: List[str], max_results_per_query: int = 3
    ) -> Tuple[List[EvidenceItem], Literal["live", "degraded"]]:
        """Run deduplicated queries concurrently across configured providers; degrade cleanly if none succeed."""
        providers = self._configured_providers()
        if not providers:
            return [], "degraded"

        unique_queries = list(dict.fromkeys(q.strip() for q in queries if q and q.strip()))[:3]
        if not unique_queries:
            return [], "degraded"

        seen_urls: set[str] = set()
        evidence: List[EvidenceItem] = []
        any_live_success = False

        dispatch = {
            "tavily": self._search_tavily,
            "brave": self._search_brave,
            "serper": self._search_serper,
            "duckduckgo": self._search_ddg,
        }

        async def _run_single_query(query: str) -> Tuple[List[EvidenceItem], bool]:
            for provider in providers:
                cb = self._breakers[provider]
                if cb.is_open:
                    continue
                try:
                    items = await dispatch[provider](query, max_results_per_query)
                    cb.record_success()
                    return items, True
                except Exception:
                    cb.record_failure()
            return [], False

        query_results = await asyncio.gather(
            *(_run_single_query(q) for q in unique_queries),
            return_exceptions=True,
        )

        for res in query_results:
            if isinstance(res, Exception):
                continue
            items, live_ok = res
            if live_ok:
                any_live_success = True
            for item in items:
                if item.url not in seen_urls:
                    seen_urls.add(item.url)
                    evidence.append(item)

        mode: Literal["live", "degraded"] = "live" if any_live_success else "degraded"
        return evidence, mode


search_router = SearchRouter()
