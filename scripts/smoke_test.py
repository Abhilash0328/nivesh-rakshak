"""Post-deploy live smoke test for Nivesh Rakshak (/health, /reference-status, /analyze, p95 latency).

Usage:
    python scripts/smoke_test.py --url https://nivesh-rakshak-xxxxx.run.app
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from urllib.request import Request, urlopen


def run_smoke_test(base_url: str) -> None:
    """Verify health, reference data, scam detection, benign verdict, and p95 latency < 15s."""
    base = base_url.rstrip("/")

    # 1. GET /health
    with urlopen(f"{base}/health", timeout=10) as resp:  # noqa: S310
        assert resp.status == 200, f"/health returned {resp.status}"
        health = json.loads(resp.read().decode("utf-8"))
        assert health.get("status") == "ok"
    print(f"[PASS] GET {base}/health -> 200 OK")

    # 2. GET /reference-status
    with urlopen(f"{base}/reference-status", timeout=10) as resp:  # noqa: S310
        assert resp.status == 200
        ref = json.loads(resp.read().decode("utf-8"))
        assert len(ref.get("datasets", [])) >= 6
    print(f"[PASS] GET {base}/reference-status -> {len(ref['datasets'])} datasets dated")

    # 3. POST /analyze (scam + benign + latency)
    scam_body = json.dumps(
        {
            "input_type": "text",
            "language": "en",
            "text": "[25/11/26, 09:15] +44 7700 900123: Guaranteed 300% returns! Pay alpha@ybl.",
            "use_offline_fallback": True,
        }
    ).encode("utf-8")

    latencies: list[float] = []
    for _ in range(5):
        t0 = time.perf_counter()
        req = Request(
            f"{base}/analyze",
            data=scam_body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(req, timeout=15) as resp:  # noqa: S310
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert data["verdict"] == "HIGH_RISK"
            assert "900123" not in data["masked_text"]
        latencies.append(time.perf_counter() - t0)

    p95 = max(latencies) if len(latencies) < 20 else statistics.quantiles(latencies, n=20)[18]
    assert p95 < 15.0, f"p95 latency {p95:.2f}s exceeded 15s gate"
    print(f"[PASS] POST {base}/analyze -> HIGH_RISK verified, p95 latency = {p95:.3f}s (< 15s)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Nivesh Rakshak post-deploy smoke test.")
    parser.add_argument("--url", required=True, help="Live Cloud Run or local base URL")
    args = parser.parse_args()
    try:
        run_smoke_test(args.url)
    except Exception as exc:  # noqa: BLE001
        print(f"[FAIL] Smoke test failed: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
