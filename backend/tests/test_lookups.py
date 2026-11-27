"""Phase 1 unit tests for all reference-data lookup functions and refresh job."""

import unittest

from backend.app.lookups import (
    domain_age,
    get_reference_metadata,
    get_sebi_warning,
    get_stock_profile,
    is_registered_adviser,
    is_typosquat,
    is_under_surveillance,
    is_valid_upi_handle,
)
from backend.jobs.refresh_reference_data import run_refresh_job


class TestPhase1Lookups(unittest.TestCase):
    """Verify all 6 lookup functions, fuzzy matching, and provenance metadata."""

    def test_is_registered_adviser_exact_regno_and_unregistered(self) -> None:
        """Exact SEBI registration numbers match; fake reg numbers return not_found."""
        hit = is_registered_adviser("INZ000031633")
        self.assertTrue(hit.is_registered)
        self.assertEqual(hit.match_type, "exact_regno")
        self.assertEqual(hit.matched_name, "Zerodha Broking Limited")
        self.assertTrue(hit.source_url.startswith("https://"))
        self.assertTrue(bool(hit.snapshot_date))

        miss = is_registered_adviser("INH000099999")
        self.assertFalse(miss.is_registered)
        self.assertEqual(miss.match_type, "not_found")
        self.assertTrue(miss.source_url.startswith("https://"))

    def test_is_registered_adviser_fuzzy_name_matching(self) -> None:
        """Fuzzy matching resolves aliases and minor spelling typos without false positives."""
        exact_alias = is_registered_adviser("Motilal Oswal")
        self.assertTrue(exact_alias.is_registered)
        self.assertEqual(exact_alias.match_type, "exact_name")
        self.assertEqual(exact_alias.matched_reg_no, "INZ000158836")

        typo = is_registered_adviser("Zerodhaa Broking")
        self.assertTrue(typo.is_registered)
        self.assertEqual(typo.match_type, "fuzzy_name")
        self.assertGreaterEqual(typo.similarity_score, 0.78)
        self.assertEqual(typo.matched_reg_no, "INZ000031633")

        unknown = is_registered_adviser("Alpha Wealth VIP Club 07")
        self.assertFalse(unknown.is_registered)
        self.assertEqual(unknown.match_type, "not_found")

    def test_is_under_surveillance(self) -> None:
        """Detects ASM/GSM surveilled scrips and clears normal large-cap/ETF tickers."""
        flagged = is_under_surveillance("gtlinfra")
        self.assertTrue(flagged.under_surveillance)
        self.assertIn("ASM", flagged.measure or "")
        self.assertTrue(flagged.source_url.startswith("https://"))

        gsm = is_under_surveillance("URJA")
        self.assertTrue(gsm.under_surveillance)
        self.assertIn("GSM", gsm.measure or "")

        clean = is_under_surveillance("NIFTYBEES")
        self.assertFalse(clean.under_surveillance)
        self.assertIsNone(clean.measure)

    def test_is_valid_upi_handle(self) -> None:
        """Validates UPI syntax, NPCI PSP handles, personal-account signals, and @valid."""
        personal = is_valid_upi_handle("9876543210@ybl")
        self.assertTrue(personal.is_valid_syntax)
        self.assertTrue(personal.is_known_psp)
        self.assertTrue(personal.looks_personal_account)
        self.assertFalse(personal.is_sebi_valid_handle)

        sebi_valid = is_valid_upi_handle("zerodha.brk@valid")
        self.assertTrue(sebi_valid.is_valid_syntax)
        self.assertTrue(sebi_valid.is_sebi_valid_handle)
        self.assertFalse(sebi_valid.looks_personal_account)

        bogus = is_valid_upi_handle("not-a-valid-upi")
        self.assertFalse(bogus.is_valid_syntax)
        self.assertFalse(bogus.is_known_psp)

    def test_domain_age(self) -> None:
        """Returns seeded age for known scam/broker domains without live network calls."""
        scam = domain_age("https://fii-block-desk.in/fii-vip.apk", allow_live_rdap=False)
        self.assertEqual(scam.domain, "fii-block-desk.in")
        self.assertIsNotNone(scam.age_days)
        self.assertTrue(scam.is_very_new)
        self.assertEqual(scam.lookup_mode, "seeded-scam-snapshot")

        official = domain_age("kite.zerodha.com", allow_live_rdap=False)
        self.assertFalse(official.is_very_new)
        self.assertEqual(official.lookup_mode, "seeded-official-broker")

        suspicious_tld = domain_age("random-quick-profit.xyz", allow_live_rdap=False)
        self.assertIsNone(suspicious_tld.age_days)
        self.assertTrue(suspicious_tld.is_very_new)

    def test_is_typosquat(self) -> None:
        """Catches typosquats, homoglyphs, and brand-impersonating domains; allows official ones."""
        self.assertFalse(is_typosquat("zerodha.com").is_typosquat)
        self.assertFalse(is_typosquat("kite.zerodha.com").is_typosquat)
        self.assertFalse(is_typosquat("www.motilaloswal.com").is_typosquat)

        homoglyph = is_typosquat("zer0dha.com")
        self.assertTrue(homoglyph.is_typosquat)
        self.assertEqual(homoglyph.matched_brand, "Zerodha Broking Limited")

        brand_lure = is_typosquat("motilal-qib-desk.in")
        self.assertTrue(brand_lure.is_typosquat)

        custom_broker = is_typosquat("paytmrnoney.com", known_brokers=["paytmmoney.com"])
        self.assertTrue(custom_broker.is_typosquat)

    def test_get_stock_profile(self) -> None:
        """Returns market cap, price/volume spike, and surveillance flags."""
        penny = get_stock_profile("GTLINFRA")
        self.assertTrue(penny.found)
        self.assertTrue(penny.is_low_cap)
        self.assertTrue(penny.has_volume_or_price_spike)
        self.assertTrue(penny.under_surveillance)

        bluechip = get_stock_profile("RELIANCE")
        self.assertTrue(bluechip.found)
        self.assertFalse(bluechip.is_low_cap)
        self.assertFalse(bluechip.has_volume_or_price_spike)
        self.assertFalse(bluechip.under_surveillance)

    def test_reference_metadata_and_refresh_job_dry_run(self) -> None:
        """Every reference dataset reports last-updated snapshot_date and passes refresh validation."""
        meta = get_reference_metadata()
        self.assertEqual(len(meta), 6)
        for item in meta:
            self.assertTrue(item["source_url"].startswith("https://"))
            self.assertTrue(bool(item["snapshot_date"]))
            self.assertGreater(item["record_count"], 0)

        warning = get_sebi_warning("guaranteed_returns")
        self.assertIsNotNone(warning)

        job_report = run_refresh_job(dry_run=True, mode="local")
        self.assertEqual(job_report["status"], "ok")
        self.assertEqual(len(job_report["datasets"]), 6)


if __name__ == "__main__":
    unittest.main()
