from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import time
from typing import Any, Dict, Optional, Tuple


def normalize_niche(niche: str) -> str:
    return re.sub(r"\s+", " ", niche.strip().lower())


def make_cache_key(prefix: str, value: str) -> str:
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
    return f"forgemind:{prefix}:{digest}"


class TTLCache:
    """Async-safe in-memory TTL cache with optional Redis backend for Vultr production."""

    def __init__(self, default_ttl_seconds: int = 1800) -> None:
        self.default_ttl = int(os.getenv("CACHE_TTL_SECONDS", str(default_ttl_seconds)))
        self._store: Dict[str, Tuple[float, Any]] = {}
        self._lock = asyncio.Lock()
        self._redis_client: Any = None
        self._redis_checked = False

    async def _get_redis(self) -> Any:
        if self._redis_checked:
            return self._redis_client
        self._redis_checked = True
        redis_url = os.getenv("REDIS_URL")
        if redis_url:
            try:
                import redis.asyncio as aioredis  # type: ignore

                self._redis_client = aioredis.from_url(redis_url, decode_responses=True)
            except Exception:
                self._redis_client = None
        return self._redis_client

    async def get(self, key: str) -> Optional[Any]:
        redis_client = await self._get_redis()
        if redis_client is not None:
            try:
                raw = await redis_client.get(key)
                if raw is not None:
                    return json.loads(raw)
            except Exception:
                pass

        async with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if time.monotonic() >= expires_at:
                del self._store[key]
                return None
            return value

    async def set(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
        ttl = ttl_seconds if ttl_seconds is not None else self.default_ttl
        redis_client = await self._get_redis()
        if redis_client is not None:
            try:
                await redis_client.setex(key, ttl, json.dumps(value))
                return
            except Exception:
                pass

        async with self._lock:
            self._store[key] = (time.monotonic() + ttl, value)

    async def clear(self) -> None:
        async with self._lock:
            self._store.clear()


workflow_cache = TTLCache()
