"""Complaint draft generator (Cybercrime/1930, SEBI SCORES, Bank Dispute) and recovery checklist.

Privacy invariant: every draft is passed through `mask_phone_numbers()` so no raw phone number
ever appears in generated complaint text—only masked identifiers like `[PHONE:+44-XXXX]`.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from backend.app.explainer import SupportedLanguage, normalize_language
from backend.app.extractor import ExtractionResult
from backend.app.masking import mask_phone_numbers
from backend.app.rules import VerdictResult


def _sanitize_draft(text: str) -> str:
    """Guarantee zero raw phone numbers remain in any generated complaint draft."""
    return mask_phone_numbers(text).masked_text


def _mask_upi_identifier(vpa: str) -> str:
    """Mask the local part of a UPI VPA while preserving the @psp handle for complaint drafts."""
    if "@" not in vpa:
        return "[MASKED-UPI]"
    local, handle = vpa.split("@", 1)
    if len(local) <= 3:
        masked_local = "*" * len(local)
    else:
        masked_local = f"{local[:2]}{'*' * (len(local) - 4)}{local[-2:]}"
    return f"{masked_local}@{handle}"


def _extract_masked_identifiers(extraction: ExtractionResult) -> dict[str, str]:
    """Collect only masked phone tokens and masked UPI/scam artefacts for complaint drafts."""
    masked_phones = sorted(
        {f"[PHONE:{c['value']}-XXXX]" for c in extraction.admin_country_codes if c.get("value")}
    )
    upis = sorted({_mask_upi_identifier(str(u["vpa"])) for u in extraction.upi_ids if u.get("vpa")})
    domains = sorted({str(d["domain"]) for d in extraction.links_and_domains if d.get("domain")})
    apps = sorted(
        {
            str(a.get("app_name") or a.get("text"))
            for a in extraction.app_download_requests
            if a.get("app_name") or a.get("text")
        }
    )
    stocks = sorted({str(s["symbol"]) for s in extraction.stock_symbols if s.get("symbol")})
    advisers = sorted(
        {
            str(a.get("reg_no") or a.get("name"))
            for a in extraction.claimed_advisers
            if a.get("reg_no") or a.get("name")
        }
    )
    return {
        "group_name": extraction.group_name or "Not specified",
        "masked_phones": ", ".join(masked_phones) if masked_phones else "None detected",
        "upis": ", ".join(upis) if upis else "None detected",
        "domains": ", ".join(domains) if domains else "None detected",
        "apps": ", ".join(apps) if apps else "None detected",
        "stocks": ", ".join(stocks) if stocks else "None detected",
        "advisers": ", ".join(advisers) if advisers else "None detected",
    }


def build_recovery_checklist(language: SupportedLanguage) -> list[dict[str, Any]]:
    """Return the 4-step post-scam recovery checklist (Freeze, Report, Evidence, Protect)."""
    checklists: dict[SupportedLanguage, list[dict[str, Any]]] = {
        "en": [
            {
                "id": "freeze",
                "title": "1. Freeze Immediately (Golden Hour)",
                "steps": [
                    "Call National Cybercrime Helpline 1930 right away if you sent money.",
                    "Call your bank's fraud desk or freeze UPI / debit card from your official banking app.",
                    "Stop all further transfers—never pay a 'tax', 'clearance', or 'unlock' fee to withdraw funds.",
                ],
            },
            {
                "id": "report",
                "title": "2. File Official Complaints",
                "steps": [
                    "Submit a financial fraud report on https://cybercrime.gov.in/ using the draft below.",
                    "Report impersonation or unregistered stock tips on SEBI SCORES (https://scores.sebi.gov.in/).",
                    "Report the WhatsApp group and admin inside WhatsApp (Group Info → Report Group).",
                ],
            },
            {
                "id": "evidence",
                "title": "3. Preserve Evidence (Do Not Delete)",
                "steps": [
                    "Export the full WhatsApp chat (.txt/.zip) and save screenshots of payment receipts and UTR numbers.",
                    "Note the UPI ID, bank account details, website URLs, and APK file name shown in the chat.",
                    "Keep SMS/email bank debit alerts safely for police and bank dispute verification.",
                ],
            },
            {
                "id": "protect",
                "title": "4. Secure Your Phone & Alert Family",
                "steps": [
                    "If you installed an APK from WhatsApp, uninstall it immediately and run Google Play Protect.",
                    "Change your banking/UPI PINs and email passwords from a clean device.",
                    "Share this warning with family members so no one else falls for the same group.",
                ],
            },
        ],
        "hi": [
            {
                "id": "freeze",
                "title": "1. तुरंत पैसे और खाता सुरक्षित करें",
                "steps": [
                    "यदि पैसे भेजे जा चुके हैं, तो तुरंत राष्ट्रीय साइबर हेल्पलाइन 1930 पर कॉल करें।",
                    "अपने बैंक के फ्रॉड हेल्पलाइन पर कॉल करके UPI या खाता अस्थायी रूप से ब्लॉक कराएँ।",
                    "आगे कोई भी पैसा न भेजें—पैसे निकालने के लिए कभी कोई 'टैक्स' या 'अनलॉक फीस' न दें।",
                ],
            },
            {
                "id": "report",
                "title": "2. आधिकारिक शिकायत दर्ज करें",
                "steps": [
                    "नीचे दिए ड्राफ्ट की मदद से https://cybercrime.gov.in/ पर ऑनलाइन शिकायत दर्ज करें।",
                    "नकली सलाहकार या ब्रोकर के नाम के दुरुपयोग की शिकायत SEBI SCORES (https://scores.sebi.gov.in/) पर करें।",
                    "व्हाट्सऐप में ग्रुप और एडमिन को Report व Block करें।",
                ],
            },
            {
                "id": "evidence",
                "title": "3. सबूत सुरक्षित रखें (चैट डिलीट न करें)",
                "steps": [
                    "व्हाट्सऐप चैट एक्सपोर्ट, भुगतान की रसीद और बैंक UTR नंबर सुरक्षित रखें।",
                    "ग्रुप में साझा की गई UPI आईडी, वेबसाइट लिंक और APK ऐप का नाम लिखकर रखें।",
                    "बैंक के SMS और ईमेल अलर्ट संभालकर रखें।",
                ],
            },
            {
                "id": "protect",
                "title": "4. फोन सुरक्षित करें और परिवार को सतर्क करें",
                "steps": [
                    "यदि व्हाट्सऐप लिंक से कोई APK ऐप इंस्टॉल किया था, तो उसे तुरंत हटाएँ और Play Protect स्कैन चलाएँ।",
                    "किसी सुरक्षित डिवाइस से अपने बैंक, UPI पिन और ईमेल पासवर्ड बदलें।",
                    "यह चेतावनी परिवार के सदस्यों के साथ साझा करें।",
                ],
            },
        ],
        "kn": [
            {
                "id": "freeze",
                "title": "1. ತಕ್ಷಣ ಹಣ ಮತ್ತು ಖಾತೆ ಸುರಕ್ಷಿತಗೊಳಿಸಿ",
                "steps": [
                    "ನೀವು ಈಗಾಗಲೇ ಹಣ ಕಳುಹಿಸಿದ್ದರೆ ತಕ್ಷಣ ರಾಷ್ಟ್ರೀಯ ಸೈಬರ್ ಸಹಾಯವಾಣಿ 1930 ಗೆ ಕರೆ ಮಾಡಿ.",
                    "ನಿಮ್ಮ ಬ್ಯಾಂಕ್ ಫ್ರಾಡ್ ಸಹಾಯವಾಣಿಗೆ ಕರೆ ಮಾಡಿ UPI ಅಥವಾ ಕಾರ್ಡ್ ಅನ್ನು ತಾತ್ಕಾಲಿಕವಾಗಿ ಬ್ಲಾಕ್ ಮಾಡಿ.",
                    "ಇನ್ನಷ್ಟು ಹಣ ಕಳುಹಿಸಬೇಡಿ—ಹಣ ಹಿಂಪಡೆಯಲು 'ತೆರಿಗೆ' ಅಥವಾ 'ಶುಲ್ಕ' ಕೇಳಿದರೆ ಪಾವತಿಸಬೇಡಿ.",
                ],
            },
            {
                "id": "report",
                "title": "2. ಅಧಿಕೃತ ದೂರು ದಾಖಲಿಸಿ",
                "steps": [
                    "ಕೆಳಗಿನ ಕರಡು ಬಳಸಿ https://cybercrime.gov.in/ ನಲ್ಲಿ ಆನ್‌ಲೈನ್ ದೂರು ಸಲ್ಲಿಸಿ.",
                    "ನಕಲಿ ಸಲಹೆಗಾರರು ಅಥವಾ ಬ್ರೋಕರ್ ಹೆಸರಿನ ದುರುಪಯೋಗದ ಬಗ್ಗೆ SEBI SCORES (https://scores.sebi.gov.in/) ನಲ್ಲಿ ದೂರು ನೀಡಿ.",
                    "ವಾಟ್ಸಾಪ್‌ನಲ್ಲಿ ಆ ಗುಂಪು ಮತ್ತು ಅಡ್ಮಿನ್ ಅನ್ನು Report ಮತ್ತು Block ಮಾಡಿ.",
                ],
            },
            {
                "id": "evidence",
                "title": "3. ಸಾಕ್ಷ್ಯಗಳನ್ನು ಉಳಿಸಿಕೊಳ್ಳಿ (ಚಾಟ್ ಅಳಿಸಬೇಡಿ)",
                "steps": [
                    "ವಾಟ್ಸಾಪ್ ಚಾಟ್ ಎಕ್ಸ್‌ಪೋರ್ಟ್, ಪಾವತಿ ರಸೀದಿ ಮತ್ತು UTR ಸಂಖ್ಯೆಯ ಸ್ಕ್ರೀನ್‌ಶಾಟ್‌ಗಳನ್ನು ಉಳಿಸಿ.",
                    "ಸಂದೇಶದಲ್ಲಿರುವ UPI ಐಡಿ, ವೆಬ್‌ಸೈಟ್ ಲಿಂಕ್ ಮತ್ತು APK ಆ್ಯಪ್ ಹೆಸರನ್ನು ಬರೆದಿಟ್ಟುಕೊಳ್ಳಿ.",
                    "ಬ್ಯಾಂಕ್ SMS ಮತ್ತು ಇಮೇಲ್ ಸಂದೇಶಗಳನ್ನು ಸುರಕ್ಷಿತವಾಗಿ ಇಟ್ಟುಕೊಳ್ಳಿ.",
                ],
            },
            {
                "id": "protect",
                "title": "4. ಫೋನ್ ಸುರಕ್ಷಿತಗೊಳಿಸಿ ಮತ್ತು ಕುಟುಂಬಕ್ಕೆ ತಿಳಿಸಿ",
                "steps": [
                    "ವಾಟ್ಸಾಪ್ ಲಿಂಕ್‌ನಿಂದ ಯಾವುದೇ APK ಆ್ಯಪ್ ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡಿದ್ದರೆ ತಕ್ಷಣ ಅನ್‌ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡಿ.",
                    "ಸುರಕ್ಷಿತ ಸಾಧನದಿಂದ ನಿಮ್ಮ ಬ್ಯಾಂಕ್/UPI ಪಿನ್ ಮತ್ತು ಇಮೇಲ್ ಪಾಸ್‌ವರ್ಡ್ ಬದಲಾಯಿಸಿ.",
                    "ಇದೇ ವಂಚನೆಗೆ ಒಳಗಾಗದಂತೆ ಕುಟುಂಬದವರಿಗೆ ಈ ಮಾಹಿತಿಯನ್ನು ಹಂಚಿಕೊಳ್ಳಿ.",
                ],
            },
        ],
    }
    return checklists[language]


def generate_complaints_and_recovery(
    verdict_result: VerdictResult,
    extraction: ExtractionResult,
    language: str = "en",
) -> dict[str, Any]:
    """Generate masked complaint drafts (1930/Cybercrime, SEBI SCORES, Bank Dispute) + recovery checklist."""
    lang = normalize_language(language)
    ids = _extract_masked_identifiers(extraction)
    today = datetime.now(UTC).date().isoformat()
    flag_summary = (
        "; ".join(f"{f.title} ({f.source_url})" for f in verdict_result.flags)
        if verdict_result.flags
        else "Suspicious investment solicitation reported for verification"
    )

    cybercrime_draft = _sanitize_draft(
        f"Subject: Suspected WhatsApp Investment Fraud Report ({verdict_result.verdict})\n"
        f"Date: {today}\n"
        f"Portal / Helpline: https://cybercrime.gov.in/ | Helpline 1930\n\n"
        f"Dear Cybercrime Cell Officer,\n"
        f"I wish to report a suspected online investment scam encountered via WhatsApp.\n"
        f"- Group Name: {ids['group_name']}\n"
        f"- Masked Admin/Sender Identifiers (country codes preserved): {ids['masked_phones']}\n"
        f"- Suspicious UPI IDs: {ids['upis']}\n"
        f"- Suspicious Links / Domains: {ids['domains']}\n"
        f"- Suspicious App / APK Names: {ids['apps']}\n"
        f"- Promoted Stocks: {ids['stocks']}\n"
        f"- Observed Red Flags: {flag_summary}\n\n"
        f"Transaction UTR / Amount (fill before submitting): [ENTER UTR & AMOUNT IF PAID]\n"
        f"Note: Phone numbers above are privacy-masked; full unmasked numbers from my original "
        f"WhatsApp export can be provided directly to the investigating officer.\n"
    )

    sebi_scores_draft = _sanitize_draft(
        f"Subject: Report of Unregistered Investment Advice / Broker Impersonation / Market Manipulation\n"
        f"Date: {today}\n"
        f"Portal: https://scores.sebi.gov.in/\n\n"
        f"To the Securities and Exchange Board of India (SEBI),\n"
        f"I am reporting suspected unregistered advisory / impersonation / pump-and-dump activity "
        f"observed on WhatsApp:\n"
        f"- WhatsApp Group: {ids['group_name']}\n"
        f"- Claimed Adviser / Reg No: {ids['advisers']}\n"
        f"- Promoted Stock Symbol(s): {ids['stocks']}\n"
        f"- Suspicious Domains / Apps: {ids['domains']} | {ids['apps']}\n"
        f"- Masked Sender Identifiers: {ids['masked_phones']}\n"
        f"- Key Findings: {flag_summary}\n\n"
        f"Requesting SEBI to review this activity and alert retail investors.\n"
    )

    bank_dispute_draft = _sanitize_draft(
        f"Subject: Urgent Unauthorized / Fraudulent UPI Investment Transfer Dispute\n"
        f"Date: {today}\n\n"
        f"To The Branch Manager / Fraud Dispute Desk,\n"
        f"I am writing to immediately dispute a suspected fraudulent investment transfer made under "
        f"deception on WhatsApp.\n"
        f"- Beneficiary UPI ID(s): {ids['upis']}\n"
        f"- Masked Counterparty Identifier(s): {ids['masked_phones']}\n"
        f"- Transaction Date & Amount: [ENTER DATE & AMOUNT]\n"
        f"- UPI Reference / UTR Number: [ENTER 12-DIGIT UTR]\n"
        f"- Cybercrime 1930 Acknowledgement No.: [ENTER 1930 ACK NO]\n\n"
        f"Please initiate an immediate recall / lien mark on the beneficiary account per RBI & NPCI "
        f"fraud-reporting guidelines and confirm the dispute reference number.\n"
    )

    return {
        "language": lang,
        "privacy_note": "All complaint drafts contain only privacy-masked phone identifiers.",
        "complaints": {
            "cybercrime_1930": {
                "title": "National Cybercrime Portal (cybercrime.gov.in) / 1930 Draft",
                "portal_url": "https://cybercrime.gov.in/",
                "helpline": "1930",
                "draft": cybercrime_draft,
            },
            "sebi_scores": {
                "title": "SEBI SCORES Complaint Draft",
                "portal_url": "https://scores.sebi.gov.in/",
                "draft": sebi_scores_draft,
            },
            "bank_dispute": {
                "title": "Bank / UPI Fraud Dispute Letter",
                "portal_url": "https://www.npci.org.in/what-we-do/upi/dispute-redressal-mechanism",
                "draft": bank_dispute_draft,
            },
        },
        "recovery_checklist": build_recovery_checklist(lang),
    }
