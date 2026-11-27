"""Unit tests for backend.app.masking."""

import unittest

from backend.app.masking import is_foreign_country_code, mask_phone_numbers


class TestPhoneMasking(unittest.TestCase):
    """Verify phone masking, VPA preservation, and foreign dialing code detection."""

    def test_masks_intl_and_indian_numbers_preserving_country_codes(self) -> None:
        """Masks digits while keeping dialing codes."""
        raw = (
            "[12/11/26, 09:15] +44 7700 900123: Join VIP desk. "
            "Call +91 98765 43210 or +1 (415) 555-0192 or 9811122233."
        )
        res = mask_phone_numbers(raw)
        self.assertEqual(res.masked_count, 4)
        self.assertNotIn("900123", res.masked_text)
        self.assertNotIn("98765", res.masked_text)
        self.assertNotIn("555-0192", res.masked_text)
        self.assertNotIn("9811122233", res.masked_text)
        self.assertIn("[PHONE:+44-XXXX]", res.masked_text)
        self.assertIn("[PHONE:+91-XXXX]", res.masked_text)
        self.assertIn("[PHONE:+1-XXXX]", res.masked_text)
        self.assertEqual(res.detected_country_codes, ["+1", "+44", "+91"])
        self.assertEqual(res.foreign_country_codes, ["+1", "+44"])

    def test_preserves_upi_vpas_and_upi_uris(self) -> None:
        """Never masks mobile-number UPI VPAs or upi://pay URIs."""
        raw = (
            "Pay to 9876543210@ybl or arjun.desk@okicici or "
            "upi://pay?pa=9988776655@paytm&pn=AlphaDesk&am=5000"
        )
        res = mask_phone_numbers(raw)
        self.assertEqual(res.masked_count, 0)
        self.assertEqual(res.masked_text, raw)
        self.assertEqual(
            res.preserved_upi_ids,
            ["9876543210@ybl", "9988776655@paytm", "arjun.desk@okicici"],
        )

    def test_idempotent_masking_and_foreign_helper(self) -> None:
        """Running masking twice leaves already-masked tokens intact."""
        first = mask_phone_numbers("Admin +971501234567")
        second = mask_phone_numbers(first.masked_text)
        self.assertEqual(second.masked_text, "[PHONE:+971-XXXX]".join(["Admin ", ""]))
        self.assertEqual(second.masked_count, 0)
        self.assertEqual(second.foreign_country_codes, ["+971"])
        self.assertTrue(is_foreign_country_code("+44"))
        self.assertFalse(is_foreign_country_code("+91"))


if __name__ == "__main__":
    unittest.main()
