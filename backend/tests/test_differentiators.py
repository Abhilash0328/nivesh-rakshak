"""Phase 6 unit tests and demo fixtures for all 8 differentiators (a-h) and flag isolation."""

import unittest

from backend.app.differentiators import (
    build_family_guardian_alert,
    build_pump_and_dump_panel,
    get_learn_quiz,
    get_trend_aggregates,
    handle_telegram_webhook,
    handle_whatsapp_webhook,
    inspect_profit_screenshot,
    record_and_query_pattern_graph,
    reset_pattern_graph_for_tests,
    scan_websites_and_apks,
)
from backend.app.explainer import explain_verdict
from backend.app.extractor import extract_findings_offline
from backend.app.verifier import run_lookups_for_extraction, verify_extraction


class TestPhase6Differentiators(unittest.TestCase):
    """Verify every differentiator (a-h) has deterministic tests and safe feature-flag isolation."""

    def setUp(self) -> None:
        reset_pattern_graph_for_tests()

    def test_a_pump_and_dump_panel(self) -> None:
        """(a) Pump-and-dump panel explains market cap, volume spike, and surveillance."""
        ext = extract_findings_offline(
            "[26/11/26, 10:04] +91 98201 11223: Buy GTLINFRA between 10:15 AM and 10:30 AM sharp before upper circuit!",
            input_type="text",
        )
        lookups = run_lookups_for_extraction(ext)
        panel = build_pump_and_dump_panel(ext, lookups)
        self.assertTrue(panel["has_pump_and_dump_risk"])
        self.assertEqual(panel["stocks"][0]["symbol"], "GTLINFRA")
        self.assertTrue(panel["stocks"][0]["under_surveillance"])
        self.assertIn("low market cap", panel["stocks"][0]["why_coordinated"])

    def test_b_fake_profit_screenshot_check(self) -> None:
        """(b) Screenshot inspection flags unrealistic ROI and editing artefacts."""
        res = inspect_profit_screenshot(
            text_hint="Screenshot shows +450% profit in 1 day with cropped timestamp and font mismatch",
            use_offline_fallback=True,
        )
        self.assertTrue(res["checked"])
        self.assertTrue(res["is_suspicious"])
        self.assertGreaterEqual(len(res["signals"]), 2)

    def test_c_fake_website_and_apk_scanner(self) -> None:
        """(c) Website/APK scanner detects typosquat broker domain and sideloaded APK."""
        ext = extract_findings_offline(
            "Download https://fii-block-desk.in/fii-vip.apk and allow unknown sources",
            input_type="text",
        )
        lookups = run_lookups_for_extraction(ext)
        scan = scan_websites_and_apks(ext, lookups)
        self.assertTrue(scan["has_high_risk_asset"])
        self.assertEqual(scan["domains"][0]["risk_level"], "HIGH")
        self.assertTrue(scan["apps"][0]["is_sideload_apk"])

    def test_d_opt_in_scam_pattern_graph_salted_hashes(self) -> None:
        """(d) Pattern graph stores only salted hashes when opted in and reports 'seen in N other reports'."""
        ext = extract_findings_offline("Pay Rs 25,000 to alpha.vip@ybl", input_type="text")

        # Opt-out: stores nothing
        no_opt = record_and_query_pattern_graph(ext, opt_in=False, enabled=True)
        self.assertFalse(no_opt["stored"])

        # First opt-in report: seen in 0 other reports
        first = record_and_query_pattern_graph(ext, opt_in=True, enabled=True)
        self.assertTrue(first["stored"])
        self.assertEqual(first["max_seen_in_other_reports"], 0)
        self.assertNotIn("alpha.vip@ybl", str(first["matches"]))

        # Second opt-in report: seen in 1 other report
        second = record_and_query_pattern_graph(ext, opt_in=True, enabled=True)
        self.assertEqual(second["max_seen_in_other_reports"], 1)

    def test_e_anonymous_trend_dashboard(self) -> None:
        """(e) Trend dashboard returns anonymous top pumped stocks and active scripts."""
        trends = get_trend_aggregates()
        self.assertTrue(trends["is_seeded_snapshot"])
        self.assertGreaterEqual(len(trends["top_pumped_stocks"]), 3)
        self.assertGreaterEqual(len(trends["active_scam_scripts"]), 3)

    def test_f_learn_mode_quiz_in_three_languages(self) -> None:
        """(f) Learn mode quiz returns 3 questions in English, Hindi, and Kannada with SEBI links."""
        for lang in ("en", "hi", "kn"):
            quiz = get_learn_quiz(lang)
            self.assertEqual(quiz["language"], lang)
            self.assertEqual(len(quiz["questions"]), 3)
            for q in quiz["questions"]:
                self.assertTrue(q["source_url"].startswith("https://"))

    def test_g_family_guardian_requires_consent(self) -> None:
        """(g) Family Guardian mode blocks without consent and sends masked alert with consent."""
        ext = extract_findings_offline(
            "[25/11/26, 09:15] +44 7700 900123: Guaranteed 300% returns! Pay alpha@ybl.",
            input_type="text",
        )
        bundle = verify_extraction(ext, use_offline_fallback=True)
        assert bundle.verdict_result is not None
        exp = explain_verdict(bundle.verdict_result, ext, language="en")

        blocked = build_family_guardian_alert(bundle.verdict_result, exp, "Amma", consent_given=False)
        self.assertFalse(blocked["sent"])
        self.assertTrue(blocked["consent_required"])

        sent = build_family_guardian_alert(bundle.verdict_result, exp, "Amma", consent_given=True)
        self.assertTrue(sent["sent"])
        self.assertIn("HIGH_RISK", sent["alert_text"])
        self.assertNotIn("900123", sent["alert_text"])

    def test_h_telegram_and_whatsapp_webhooks(self) -> None:
        """(h) Telegram and WhatsApp webhooks respect ENABLE_BOT_WEBHOOKS flag and return cited verdicts."""
        tg_update = {
            "message": {
                "chat": {"id": 12345},
                "text": "+44 7700 900123: Guaranteed 300% assured returns! Pay scam@ybl.",
            }
        }
        disabled = handle_telegram_webhook(tg_update, enabled=False)
        self.assertFalse(disabled["ok"])

        tg_ok = handle_telegram_webhook(tg_update, enabled=True)
        self.assertTrue(tg_ok["ok"])
        self.assertEqual(tg_ok["verdict"], "HIGH_RISK")
        self.assertIn("1930", tg_ok["text"])

        wa_payload = {
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "messages": [
                                    {
                                        "from": "919845012345",
                                        "text": {"body": "Download https://fii-block-desk.in/fii-vip.apk"},
                                    }
                                ]
                            }
                        }
                    ]
                }
            ]
        }
        wa_ok = handle_whatsapp_webhook(wa_payload, enabled=True)
        self.assertTrue(wa_ok["ok"])
        self.assertEqual(wa_ok["verdict"], "HIGH_RISK")
        self.assertNotIn("9845012345", wa_ok["to_masked"])


if __name__ == "__main__":
    unittest.main()
