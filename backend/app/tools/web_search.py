from __future__ import annotations

from typing import Any, Dict, List


def search_web(query: str) -> List[Dict[str, Any]]:
    """Lazy-import DuckDuckGo fallback so missing optional dependency never breaks app startup."""
    try:
        from duckduckgo_search import DDGS  # type: ignore
    except ImportError:
        return []

    formatted_results: List[Dict[str, Any]] = []
    try:
        with DDGS() as ddgs:
            results = ddgs.text(
                keywords=query,
                region="wt-wt",
                safesearch="off",
                max_results=5,
            )
            for r in results:
                formatted_results.append(
                    {
                        "title": r.get("title", ""),
                        "content": r.get("body", ""),
                        "url": r.get("href", ""),
                    }
                )
    except Exception:
        return []

    return formatted_results
