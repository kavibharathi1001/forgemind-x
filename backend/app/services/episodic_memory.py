from __future__ import annotations

import asyncio
import json
import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Set

from app.core.state import EvidenceItem

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "episodic_memory.db"


def _tokenize(text: str) -> Set[str]:
    return {w for w in re.findall(r"[a-z0-9]{3,}", (text or "").lower())}


def _jaccard(a: Set[str], b: Set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


class EpisodicMemoryStore:
    """Lightweight async-safe SQLite store for cross-session verified research recall."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        self.db_path = Path(db_path) if db_path else Path(os.getenv("EPISODIC_DB_PATH", str(DEFAULT_DB_PATH)))
        self._lock = asyncio.Lock()
        self._initialized = False

    def _ensure_schema_sync(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS episodic_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    normalized_niche TEXT NOT NULL,
                    keywords TEXT NOT NULL,
                    evidence_json TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    created_at REAL NOT NULL
                )
                """
            )
            conn.commit()
        self._initialized = True

    def _recall_sync(self, normalized_niche: str, max_age_days: int = 14, limit: int = 3) -> List[EvidenceItem]:
        if not self._initialized:
            self._ensure_schema_sync()

        cutoff = time.time() - (max_age_days * 86400)
        query_tokens = _tokenize(normalized_niche)
        if not query_tokens:
            return []

        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT keywords, evidence_json FROM episodic_records WHERE created_at >= ? ORDER BY created_at DESC LIMIT 50",
                (cutoff,),
            ).fetchall()

        scored_items: List[tuple[float, EvidenceItem]] = []
        seen_urls: Set[str] = set()

        for kw_json, ev_json in rows:
            try:
                kw_tokens = set(json.loads(kw_json))
                sim = _jaccard(query_tokens, kw_tokens)
                if sim < 0.35:
                    continue
                items = json.loads(ev_json)
                for raw in items:
                    url = raw.get("url", "")
                    if not url or url in seen_urls:
                        continue
                    seen_urls.add(url)
                    scored_items.append(
                        (
                            sim,
                            EvidenceItem(
                                title=raw.get("title", url),
                                url=url,
                                snippet=raw.get("snippet", ""),
                                provider="episodic_memory",
                                provenance="verified",
                            ),
                        )
                    )
            except Exception:
                continue

        scored_items.sort(key=lambda x: x[0], reverse=True)
        return [item for _, item in scored_items[:limit]]

    def _persist_sync(
        self,
        normalized_niche: str,
        evidence: List[EvidenceItem],
        summary: str,
    ) -> int:
        if not self._initialized:
            self._ensure_schema_sync()

        verified = [e for e in evidence if e.url and e.provider != "episodic_memory"]
        if not verified:
            return 0

        keywords = sorted(_tokenize(normalized_niche))
        payload = [
            {"title": e.title, "url": e.url, "snippet": e.snippet[:300]}
            for e in verified[:6]
        ]

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO episodic_records (normalized_niche, keywords, evidence_json, summary, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    normalized_niche,
                    json.dumps(keywords),
                    json.dumps(payload),
                    (summary or "")[:400],
                    time.time(),
                ),
            )
            conn.commit()
        return len(payload)

    async def recall(self, normalized_niche: str, limit: int = 3) -> List[EvidenceItem]:
        async with self._lock:
            return await asyncio.to_thread(self._recall_sync, normalized_niche, 14, limit)

    async def persist(self, normalized_niche: str, evidence: List[EvidenceItem], summary: str) -> int:
        async with self._lock:
            return await asyncio.to_thread(self._persist_sync, normalized_niche, evidence, summary)


episodic_memory = EpisodicMemoryStore()
