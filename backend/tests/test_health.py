"""Phase 0 health check unit and HTTP tests."""

import json
import threading
import unittest
from datetime import UTC, datetime
from urllib.request import urlopen

from backend.app.main import FASTAPI_AVAILABLE, get_health_payload, run_fallback_server


class TestHealthEndpoint(unittest.TestCase):
    """Verify the /health payload and HTTP response."""

    def test_get_health_payload_fields(self) -> None:
        """Ensure health payload returns ok status and required metadata."""
        fixed = datetime(2026, 11, 26, 12, 0, 0, tzinfo=UTC)
        payload = get_health_payload(now=fixed)

        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["service"], "nivesh-rakshak-api")
        self.assertEqual(payload["version"], "0.1.0")
        self.assertEqual(payload["phase"], "phase-2")
        self.assertEqual(payload["timestamp"], "2026-11-26T12:00:00+00:00")

    def test_http_health_returns_200(self) -> None:
        """Verify /health returns HTTP 200 and valid JSON over HTTP."""
        server = run_fallback_server(host="127.0.0.1", port=0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urlopen(f"http://127.0.0.1:{port}/health", timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(data["status"], "ok")
                self.assertEqual(data["service"], "nivesh-rakshak-api")
        finally:
            server.shutdown()
            server.server_close()

    def test_fastapi_app_if_installed(self) -> None:
        """Verify FastAPI TestClient /health when FastAPI is installed."""
        if not FASTAPI_AVAILABLE:
            self.skipTest("FastAPI not installed in container; tested via stdlib HTTP.")
        from fastapi.testclient import TestClient  # type: ignore[import-not-found]

        from backend.app.main import create_app

        client = TestClient(create_app())
        response = client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")


if __name__ == "__main__":
    unittest.main()
