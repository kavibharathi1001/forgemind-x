from __future__ import annotations

import os
import sys
import time
import httpx


def main() -> int:
    base_url = os.getenv("FORGEMIND_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
    niche = os.getenv("SMOKE_TEST_NICHE", "AI water leak detection")

    with httpx.Client(timeout=120.0) as client:
        h = client.get(f"{base_url}/health")
        print(f"GET /health -> {h.status_code} {h.json()}")
        assert h.status_code == 200

        r = client.get(f"{base_url}/ready")
        print(f"GET /ready -> {r.status_code} {r.json()}")
        if r.status_code != 200:
            print("Backend not ready (missing GROQ_API_KEY/GROQ_MODEL). Skipping live workflow test.")
            return 0

        t1 = time.perf_counter()
        resp1 = client.post(f"{base_url}/startup-workflow", json={"niche": niche})
        dt1 = time.perf_counter() - t1
        assert resp1.status_code == 200, f"Expected 200, got {resp1.status_code}: {resp1.text}"
        body1 = resp1.json()
        wf = body1["workflow"]
        expected_keys = {"startup_idea", "market_analysis", "competitor_analysis", "product_plan", "pitch"}
        assert set(wf.keys()) == expected_keys, f"Unexpected keys: {wf.keys()}"
        assert "swot" not in str(wf).lower(), "SWOT leakage detected!"
        print(f"POST /startup-workflow (1st) -> 200 OK in {dt1:.2f}s (cache_hit={body1['meta']['cache_hit']})")

        t2 = time.perf_counter()
        resp2 = client.post(f"{base_url}/startup-workflow", json={"niche": niche})
        dt2 = time.perf_counter() - t2
        assert resp2.status_code == 200
        body2 = resp2.json()
        assert body2["meta"]["cache_hit"] is True, "Expected cache_hit=True on repeat request!"
        print(f"POST /startup-workflow (2nd) -> 200 OK in {dt2:.4f}s (cache_hit={body2['meta']['cache_hit']})")

    return 0


if __name__ == "__main__":
    sys.exit(main())
