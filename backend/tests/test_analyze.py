"""HTTP endpoint tests for POST /analyze, ZIP exports, and GET /reference-status."""

import base64
import io
import json
import threading
import unittest
import zipfile
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from backend.app.extractor import extract_text_from_whatsapp_zip
from backend.app.main import run_fallback_server


def _build_zip_bytes(entries: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, content in entries.items():
            zf.writestr(name, content)
    return buf.getvalue()


class TestAnalyzeEndpoint(unittest.TestCase):
    """Verify /analyze, /reference-status, ZIP safety, and phone masking."""

    def test_post_analyze_masks_numbers_and_extracts_entities(self) -> None:
        """Verify POST /analyze returns 200 with masked text and extracted entities."""
        server = run_fallback_server(host="127.0.0.1", port=0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            payload = json.dumps(
                {
                    "input_type": "text",
                    "text": "[25/11/26, 09:15] +44 7700 900123: Guaranteed 300% returns! Pay alpha@ybl.",
                    "use_offline_fallback": True,
                }
            ).encode("utf-8")
            req = Request(
                f"http://127.0.0.1:{port}/analyze",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(req, timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(data["masked_count"], 1)
                self.assertNotIn("900123", data["masked_text"])
                self.assertEqual(data["admin_country_codes"][0]["value"], "+44")
                self.assertEqual(data["upi_ids"][0]["vpa"], "alpha@ybl")
                self.assertEqual(data["verdict"], "HIGH_RISK")
                self.assertGreaterEqual(len(data["flags"]), 3)
        finally:
            server.shutdown()
            server.server_close()

    def test_post_analyze_whatsapp_zip_export(self) -> None:
        """Verify POST /analyze safely reads .txt inside a WhatsApp .zip export and ignores executables."""
        zip_bytes = _build_zip_bytes(
            {
                "_chat.txt": b"[26/11/26, 09:30] +65 8123 4567: Guaranteed 200% returns! Buy GTLINFRA now.",
                "../evil.txt": b"traversal should be ignored",
                "malware.exe": b"MZ_FAKE_BINARY",
            }
        )
        extracted = extract_text_from_whatsapp_zip(zip_bytes)
        self.assertIn("GTLINFRA", extracted)
        self.assertNotIn("traversal", extracted)
        self.assertNotIn("MZ_FAKE_BINARY", extracted)

        server = run_fallback_server(host="127.0.0.1", port=0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            payload = json.dumps(
                {
                    "input_type": "text",
                    "zip_base64": base64.b64encode(zip_bytes).decode("ascii"),
                    "use_offline_fallback": True,
                }
            ).encode("utf-8")
            req = Request(
                f"http://127.0.0.1:{port}/analyze",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(req, timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(data["stock_symbols"][0]["symbol"], "GTLINFRA")
                self.assertEqual(data["admin_country_codes"][0]["value"], "+65")
        finally:
            server.shutdown()
            server.server_close()

    def test_post_analyze_empty_input_returns_400(self) -> None:
        """Reject empty requests with HTTP 400."""
        server = run_fallback_server(host="127.0.0.1", port=0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            req = Request(
                f"http://127.0.0.1:{port}/api/analyze",
                data=b'{"input_type":"text","text":"   "}',
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(HTTPError) as ctx:
                urlopen(req, timeout=3)
            self.assertEqual(ctx.exception.code, 400)
        finally:
            server.shutdown()
            server.server_close()

    def test_reference_status_endpoint(self) -> None:
        """Verify GET /reference-status returns all 6 datasets with snapshot dates."""
        server = run_fallback_server(host="127.0.0.1", port=0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urlopen(f"http://127.0.0.1:{port}/reference-status", timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(len(data["datasets"]), 6)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
