"""Phase 4 tests: 20 sample verdicts per language (en/hi/kn = 60 total), citations, and PII-free drafts."""

import json
import re
import threading
import unittest
from urllib.request import Request, urlopen

from backend.app.complaints import generate_complaints_and_recovery
from backend.app.explainer import explain_verdict
from backend.app.extractor import extract_findings_offline
from backend.app.main import run_fallback_server
from backend.app.verifier import verify_extraction

_RAW_PHONE_LEAK_RE = re.compile(r"(?:\+\d{1,3}[\s-]?\d{4,}|\b[6-9]\d{4}[\s-]?\d{5}\b)")
_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_KANNADA_RE = re.compile(r"[\u0C80-\u0CFF]")

# 20 distinct test inputs spanning scams, pump-and-dump, APKs, URLs, QRs, UPIs, impersonation, and benign chats
SAMPLE_CASES: list[tuple[str, str]] = [
    ("text", "[25/11/26, 09:15] +44 7700 900123: Guaranteed 300% assured returns! Pay alpha.vip@ybl."),
    ("text", "[26/11/26, 10:04] +91 98201 11223: Buy GTLINFRA between 10:15 AM and 10:30 AM sharp before upper circuit!"),
    ("text", "[24/11/26, 14:10] +65 8123 4567: Motilal Oswal Institutional QIB Desk! Download https://fii-block-desk.in/fii-vip.apk"),
    ("text", "[26/11/26, 18:20] +1 415 555 0192: Old group was banned! Move to our new VIP backup group via https://chat.whatsapp.com/Vip99"),
    ("qr", "upi://pay?pa=9876543210@ybl&pn=Rajesh%20VIP&am=25000&tn=Margin\n+91 98765 00112: Pay immediately for guaranteed 200% monthly return."),
    ("text", "[26/11/26, 20:05] +91 98450 12345: Continued my monthly SIP in NIFTYBEES on Zerodha. No guarantees in equity."),
    ("url", "https://zerodha-vip-trade.com/institutional-login"),
    ("app", "AngelOne_QIB_Pro_v4.apk"),
    ("upi", "9845098450@okicici"),
    ("text", "[27/11/26, 09:05] +971 50 123 4567: Join Vijay Kedia exclusive club!\n+91 98100 22334: Booked +35% profit yesterday!\n+91 98100 55667: Booked +35% profit yesterday!"),
    ("text", "[27/11/26, 10:00] +91 98222 33445: I am SEBI registered adviser INH000099999. Sure shot jackpot call today!"),
    ("text", "[27/11/26, 10:15] +91 99001 12233: Buy URJA immediately before it locks in upper circuit today only!"),
    ("text", "[27/11/26, 10:30] +44 7911 123456: Zerodha official VIP desk institutional discount on TATAMOTORS!"),
    ("url", "https://motilal-qib-desk.in/apply"),
    ("url", "https://groww-ipo-allotment.xyz/block"),
    ("text", "[27/11/26, 11:00] +91 98455 66778: Your withdrawal is blocked. Pay tax to withdraw Rs 50,000 to scam.tax@ybl."),
    ("text", "[27/11/26, 11:15] +91 98765 43210: Buy RPOWER between 11:30 AM and 11:45 AM sharp, members booked +42% profit yesterday!"),
    ("text", "[27/11/26, 12:00] +91 98111 22333: Reading annual report of HDFCBANK and INFY for long term investing."),
    ("text", "[27/11/26, 12:30] +60 12 345 6789: Install our official trading APK and allow unknown sources for zero risk daily profit."),
    ("text", "[27/11/26, 13:00] +91 98450 99887: Reviewing my PPF and Nifty 50 index fund allocation for retirement."),
]


class TestPhase4MultilingualAndComplaints(unittest.TestCase):
    """Verify 20 verdicts x 3 languages = 60 outputs, citations, and zero PII leaks."""

    def test_twenty_verdicts_per_language_and_masked_complaints(self) -> None:
        """Generate 20 verdicts each in en, hi, and kn; verify scripts, citations, and masked drafts."""
        self.assertEqual(len(SAMPLE_CASES), 20)

        for lang in ("en", "hi", "kn"):
            for idx, (input_type, raw_text) in enumerate(SAMPLE_CASES):
                ext = extract_findings_offline(raw_text, input_type=input_type)
                bundle = verify_extraction(ext, use_offline_fallback=True)
                assert bundle.verdict_result is not None

                exp = explain_verdict(bundle.verdict_result, ext, language=lang, use_offline_fallback=True)
                comp = generate_complaints_and_recovery(bundle.verdict_result, ext, language=lang)

                self.assertEqual(exp["language"], lang)
                self.assertTrue(len(exp["badge"]) >= 5)
                self.assertTrue(len(exp["summary"]) >= 25)
                self.assertNotIn("safe", exp["badge"].lower())
                self.assertNotIn("safe", exp["summary"].lower())

                # Script integrity checks for Hindi (Devanagari) and Kannada
                if lang == "hi":
                    self.assertRegex(exp["summary"], _DEVANAGARI_RE, f"Case {idx} hi summary missing Devanagari")
                elif lang == "kn":
                    self.assertRegex(exp["summary"], _KANNADA_RE, f"Case {idx} kn summary missing Kannada")

                # Citation per flag
                self.assertEqual(len(exp["flag_explanations"]), len(bundle.verdict_result.flags))
                for flag_exp in exp["flag_explanations"]:
                    self.assertTrue(flag_exp["source_url"].startswith("https://"))
                    self.assertTrue(bool(flag_exp["snapshot_date"]))

                # Recovery checklist has all 4 stages
                stage_ids = [s["id"] for s in comp["recovery_checklist"]]
                self.assertEqual(stage_ids, ["freeze", "report", "evidence", "protect"])

                # Complaint drafts contain ZERO unmasked phone numbers
                for draft_key, draft_obj in comp["complaints"].items():
                    draft_text = draft_obj["draft"]
                    self.assertIsNone(
                        _RAW_PHONE_LEAK_RE.search(draft_text),
                        f"Raw phone leak in {draft_key} for case {idx} ({lang}): {draft_text}",
                    )

    def test_analyze_endpoint_returns_kannada_and_complaints(self) -> None:
        """POST /analyze with language='kn' returns Kannada explanation, drafts, and checklist."""
        server = run_fallback_server(host="127.0.0.1", port=0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            payload = json.dumps(
                {
                    "input_type": "text",
                    "language": "kn",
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
                self.assertEqual(data["explanation"]["language"], "kn")
                self.assertRegex(data["explanation"]["summary"], _KANNADA_RE)
                self.assertIn("cybercrime_1930", data["complaints"])
                self.assertIn("sebi_scores", data["complaints"])
                self.assertIn("bank_dispute", data["complaints"])
                self.assertNotIn("900123", data["complaints"]["cybercrime_1930"]["draft"])
                self.assertEqual(len(data["recovery_checklist"]), 4)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
