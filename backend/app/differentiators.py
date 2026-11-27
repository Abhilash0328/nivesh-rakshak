"""Phase 6 Differentiators (a-h) behind strict feature flags and fault isolation.

All features here are additive: any error is caught by callers so a differentiator
failure NEVER breaks the core /analyze verification pipeline.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
from collections import Counter
from typing import Any

from backend.app.explainer import SupportedLanguage, explain_verdict, normalize_language
from backend.app.extractor import ExtractionResult, extract_findings
from backend.app.rules import VerdictResult
from backend.app.verifier import verify_extraction

SNAPSHOT_DATE = "2026-11-27"

# In-memory salted-hash store (mirrors Firestore `scam_hashes` when running locally)
_PATTERN_GRAPH_COUNTS: Counter[str] = Counter()
_SEEDED_TRENDS: dict[str, Any] = {
    "snapshot_date": SNAPSHOT_DATE,
    "is_seeded_snapshot": True,
    "honesty_note": "Anonymous aggregated counts combining seeded hackathon baseline with in-session opt-in checks. Zero PII or chat text stored.",
    "top_pumped_stocks": [
        {"symbol": "GTLINFRA", "reports": 18, "surveillance": "ASM Long-Term Stage I"},
        {"symbol": "RPOWER", "reports": 14, "surveillance": "ASM Short-Term Stage I"},
        {"symbol": "URJA", "reports": 11, "surveillance": "GSM Stage II"},
    ],
    "active_scam_scripts": [
        {"script": "Fake FII / QIB Institutional APK", "share_pct": 38},
        {"script": "Low-Cap Upper-Circuit Pump & Dump", "share_pct": 29},
        {"script": "Foreign Admin VIP Guaranteed Returns", "share_pct": 21},
        {"script": "Personal UPI Margin Collection", "share_pct": 12},
    ],
}


# ---------------------------------------------------------------------------
# (a) Pump-and-Dump Panel
# ---------------------------------------------------------------------------
def build_pump_and_dump_panel(
    extraction: ExtractionResult,
    lookups: dict[str, Any],
) -> dict[str, Any]:
    """Build market-cap, volume/price spike, surveillance, and coordination summary."""
    stocks: list[dict[str, Any]] = list(lookups.get("stocks", []))
    flagged_stocks: list[dict[str, Any]] = []

    for stk in stocks:
        if not stk.get("found") and not stk.get("under_surveillance"):
            continue
        reasons: list[str] = []
        if stk.get("is_low_cap"):
            reasons.append(f"low market cap (₹{stk.get('market_cap_cr')} Cr)")
        if stk.get("has_volume_or_price_spike"):
            reasons.append(
                f"sharp recent move (+{stk.get('recent_price_change_30d_pct')}% in 30d, "
                f"{stk.get('recent_volume_spike_ratio')}x normal volume)"
            )
        if stk.get("under_surveillance"):
            reasons.append(f"on exchange surveillance ({stk.get('surveillance_measure')})")
        if extraction.urgency_phrases:
            reasons.append("paired with urgent fixed-time buy instructions")
        if extraction.profit_claims:
            reasons.append("reinforced by group profit claims")

        is_coordinated = bool(
            stk.get("is_low_cap")
            and (stk.get("has_volume_or_price_spike") or extraction.urgency_phrases)
        )
        flagged_stocks.append(
            {
                "symbol": stk["symbol"],
                "company_name": stk.get("company_name"),
                "market_cap_cr": stk.get("market_cap_cr"),
                "cap_category": stk.get("cap_category"),
                "recent_price_change_30d_pct": stk.get("recent_price_change_30d_pct"),
                "recent_volume_spike_ratio": stk.get("recent_volume_spike_ratio"),
                "under_surveillance": bool(stk.get("under_surveillance")),
                "surveillance_measure": stk.get("surveillance_measure"),
                "looks_coordinated": is_coordinated,
                "why_coordinated": (
                    f"{stk['symbol']} shows " + ", ".join(reasons) + "."
                    if reasons
                    else f"{stk['symbol']} shows no pump-and-dump indicators in our snapshot."
                ),
                "source_url": stk.get("source_url"),
                "snapshot_date": stk.get("snapshot_date", SNAPSHOT_DATE),
            }
        )

    return {
        "has_pump_and_dump_risk": any(s["looks_coordinated"] for s in flagged_stocks),
        "stocks": flagged_stocks,
    }


# ---------------------------------------------------------------------------
# (b) Fake-Profit-Screenshot Check (Gemini Vision + heuristic fallback)
# ---------------------------------------------------------------------------
def inspect_profit_screenshot(
    image_base64: str | None = None,
    image_mime_type: str | None = None,
    text_hint: str = "",
    use_offline_fallback: bool = True,
) -> dict[str, Any]:
    """Check trading profit screenshots for editing artefacts, font/timestamp mismatch, or template cues."""
    signals: list[dict[str, str]] = []
    lower_hint = text_hint.lower()

    # Deterministic text/OCR cues (works offline and supplements Vision)
    if re.search(r"\b(?:[2-9]\d{2}|[1-9]\d{3})%\s*(?:profit|roi|return|gain)\b", lower_hint):
        signals.append(
            {
                "signal": "unrealistic_roi_figure",
                "detail": "Screenshot text displays an extreme triple/quadruple-digit ROI claim.",
            }
        )
    if any(k in lower_hint for k in ("font mismatch", "edited screenshot", "photoshop", "cropped timestamp")):
        signals.append(
            {
                "signal": "editing_artefact_cue",
                "detail": "Visual or metadata cue indicates edited P&L digits or cropped timestamp.",
            }
        )

    api_key = os.getenv("GEMINI_API_KEY", "")
    source = "heuristic-offline"
    if image_base64 and image_mime_type and not use_offline_fallback and api_key and api_key != "MY_GEMINI_API_KEY":
        try:
            from google import genai  # type: ignore[import-not-found]
            from google.genai import types  # type: ignore[import-not-found]

            client = genai.Client(api_key=api_key)
            prompt = (
                "Inspect this trading profit screenshot for tampering signals: "
                "(1) editing artefacts around P&L numbers, (2) font or alignment mismatch, "
                "(3) inconsistent timestamps/battery/status bar, or (4) fake broker UI template. "
                'Return strict JSON: {"suspicious": bool, "signals": [{"signal": str, "detail": str}]}.'
            )
            resp = client.models.generate_content(
                model="gemini-4-hydrogen",
                contents=[
                    types.Part.from_bytes(
                        data=base64.b64decode(image_base64),
                        mime_type=image_mime_type,
                    ),
                    prompt,
                ],
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            parsed = json.loads((resp.text or "{}").strip())
            if isinstance(parsed, dict) and isinstance(parsed.get("signals"), list):
                for item in parsed["signals"]:
                    if isinstance(item, dict) and item.get("detail"):
                        signals.append(
                            {
                                "signal": str(item.get("signal") or "vision_anomaly"),
                                "detail": str(item["detail"]),
                            }
                        )
                source = "gemini-4-hydrogen-vision"
        except Exception:  # noqa: BLE001
            source = "heuristic-fallback"

    return {
        "checked": bool(image_base64 or text_hint),
        "is_suspicious": len(signals) > 0,
        "signals": signals,
        "source": source,
    }


# ---------------------------------------------------------------------------
# (c) Fake-Website / APK Scanner
# ---------------------------------------------------------------------------
def scan_websites_and_apks(
    extraction: ExtractionResult,
    lookups: dict[str, Any],
) -> dict[str, Any]:
    """Aggregate domain age, typosquat status, and Play Store / APK sideload safety checks."""
    domain_reports: list[dict[str, Any]] = []
    for dom in lookups.get("domains", []):
        risk = (
            "HIGH"
            if (dom.get("is_typosquat") or dom.get("known_scam_category"))
            else "MEDIUM"
            if dom.get("is_very_new")
            else "LOW"
        )
        domain_reports.append(
            {
                "domain": dom["domain"],
                "age_days": dom.get("age_days"),
                "is_very_new": bool(dom.get("is_very_new")),
                "is_typosquat": bool(dom.get("is_typosquat")),
                "matched_brand": dom.get("matched_brand"),
                "risk_level": risk,
                "source_url": dom.get("source_url"),
                "snapshot_date": dom.get("snapshot_date", SNAPSHOT_DATE),
            }
        )

    apk_reports: list[dict[str, Any]] = []
    for app in extraction.app_download_requests:
        name = str(app.get("app_name") or app.get("text") or "Unknown app")
        is_apk = bool(app.get("is_apk")) or name.lower().endswith(".apk")
        apk_reports.append(
            {
                "app_name": name,
                "is_sideload_apk": is_apk,
                "official_store_verified": False,
                "verdict": "UNOFFICIAL_APK_RISK" if is_apk else "VERIFY_PLAY_STORE_PUBLISHER",
                "guidance": (
                    "Never install .apk files shared on WhatsApp. Verify the broker app publisher "
                    "directly on Google Play Store or Apple App Store."
                ),
            }
        )

    return {
        "domains": domain_reports,
        "apps": apk_reports,
        "has_high_risk_asset": any(d["risk_level"] == "HIGH" for d in domain_reports)
        or any(a["is_sideload_apk"] for a in apk_reports),
    }


# ---------------------------------------------------------------------------
# (d) Opt-in Scam-Pattern Graph (Salted One-Way Hashes Only)
# ---------------------------------------------------------------------------
def _salted_hash(kind: str, value: str) -> str:
    """Compute a one-way HMAC-SHA256 hash using HASH_SALT (never reversible)."""
    salt = os.getenv("HASH_SALT", "nivesh-rakshak-dev-salt").encode()
    msg = f"{kind}:{value.strip().lower()}".encode()
    return hmac.new(salt, msg, hashlib.sha256).hexdigest()


def record_and_query_pattern_graph(
    extraction: ExtractionResult,
    opt_in: bool = False,
    enabled: bool = True,
) -> dict[str, Any]:
    """Store/query ONLY one-way salted hashes of UPI IDs & domains when user opts in."""
    if not enabled or not opt_in:
        return {
            "opt_in": False,
            "stored": False,
            "matches": [],
            "max_seen_in_other_reports": 0,
            "privacy_note": "Opt-in disabled; no hashes were recorded or queried.",
        }

    candidates: list[tuple[str, str]] = []
    for u in extraction.upi_ids:
        if u.get("vpa"):
            candidates.append(("upi", str(u["vpa"])))
    for d in extraction.links_and_domains:
        dom = str(d.get("domain") or "")
        if dom and dom not in {"chat.whatsapp.com", "t.me"}:
            candidates.append(("domain", dom))

    matches: list[dict[str, Any]] = []
    max_other = 0
    for kind, val in candidates:
        digest = _salted_hash(kind, val)
        prior_count = _PATTERN_GRAPH_COUNTS[digest]
        _PATTERN_GRAPH_COUNTS[digest] = prior_count + 1
        max_other = max(max_other, prior_count)
        matches.append(
            {
                "indicator_type": kind,
                "hash_prefix": digest[:12],
                "seen_in_other_reports": prior_count,
            }
        )

    return {
        "opt_in": True,
        "stored": len(candidates) > 0,
        "matches": matches,
        "max_seen_in_other_reports": max_other,
        "privacy_note": "Only salted SHA-256 hashes of indicators were processed; no chat text or phone numbers stored.",
    }


def reset_pattern_graph_for_tests() -> None:
    """Clear in-memory pattern graph state between unit tests."""
    _PATTERN_GRAPH_COUNTS.clear()


# ---------------------------------------------------------------------------
# (e) Anonymous Trend Dashboard
# ---------------------------------------------------------------------------
def get_trend_aggregates() -> dict[str, Any]:
    """Return anonymous top pumped stocks and active scam script aggregates."""
    return {
        **_SEEDED_TRENDS,
        "opt_in_hashed_indicators_tracked": len(_PATTERN_GRAPH_COUNTS),
    }


# ---------------------------------------------------------------------------
# (f) Learn Mode ("Spot the Red Flag" Quiz in en / hi / kn)
# ---------------------------------------------------------------------------
def get_learn_quiz(language: str = "en") -> dict[str, Any]:
    """Return interactive 'Spot the Red Flag' quiz questions in English, Hindi, or Kannada."""
    lang: SupportedLanguage = normalize_language(language)
    questions = [
        {
            "id": "q1_guaranteed",
            "scenario": {
                "en": "A WhatsApp admin from +44 promises '250% guaranteed return in 15 days, zero risk' if you send ₹20,000 to a @ybl UPI.",
                "hi": "+44 विदेशी नंबर वाला एडमिन कहता है कि @ybl UPI पर ₹20,000 भेजने पर '15 दिन में 250% पक्का मुनाफा, बिना जोखिम' मिलेगा।",
                "kn": "+44 ವಿದೇಶಿ ಸಂಖ್ಯೆಯ ಅಡ್ಮಿನ್ @ybl UPI ಗೆ ₹20,000 ಕಳುಹಿಸಿದರೆ '15 ದಿನದಲ್ಲಿ 250% ಖಚಿತ ಲಾಭ, ಅಪಾಯವಿಲ್ಲ' ಎನ್ನುತ್ತಾನೆ.",
            }[lang],
            "options": {
                "en": ["Genuine SEBI offer", "HIGH RISK scam — guaranteed returns & personal UPI"],
                "hi": ["असली SEBI ऑफर", "उच्च जोखिम धोखाधड़ी — पक्का मुनाफा और निजी UPI"],
                "kn": ["ನಿಜವಾದ SEBI ಆಫರ್", "ಹೆಚ್ಚಿನ ಅಪಾಯ ವಂಚನೆ — ಖಚಿತ ಲಾಭ ಮತ್ತು ವೈಯಕ್ತಿಕ UPI"],
            }[lang],
            "correct_index": 1,
            "explanation": {
                "en": "SEBI prohibits promising guaranteed equity returns, and brokers never collect investment money in personal UPI accounts.",
                "hi": "SEBI शेयर बाजार में पक्के मुनाफे का वादा करने पर रोक लगाता है और असली ब्रोकर निजी UPI में पैसे नहीं लेते।",
                "kn": "SEBI ಷೇರು ಮಾರುಕಟ್ಟೆಯಲ್ಲಿ ಖಚಿತ ಲಾಭದ ಭರವಸೆಯನ್ನು ನಿಷೇಧಿಸಿದೆ ಮತ್ತು ಬ್ರೋಕರ್‌ಗಳು ವೈಯಕ್ತಿಕ UPI ನಲ್ಲಿ ಹಣ ಪಡೆಯುವುದಿಲ್ಲ.",
            }[lang],
            "source_url": "https://www.sebi.gov.in/legal/regulations.html",
        },
        {
            "id": "q2_pump_dump",
            "scenario": {
                "en": "A polite Indian group says: 'Buy GTLINFRA between 10:15 AM and 10:30 AM sharp before upper circuit! Members booked +45% yesterday.'",
                "hi": "एक भारतीय ग्रुप कहता है: 'सुबह 10:15 से 10:30 के बीच तुरंत GTLINFRA खरीदें, अपर सर्किट लगने वाला है!'",
                "kn": "ಒಂದು ಗುಂಪು ಹೇಳುತ್ತದೆ: 'ಬೆಳಿಗ್ಗೆ 10:15 ರಿಂದ 10:30 ರ ಒಳಗೆ ತಕ್ಷಣ GTLINFRA ಖರೀದಿಸಿ, ಅಪ್ಪರ್ ಸರ್ಕ್ಯೂಟ್ ಆಗಲಿದೆ!'",
            }[lang],
            "options": {
                "en": ["Pump-and-dump coordination on a surveilled low-cap stock", "Normal long-term SIP advice"],
                "hi": ["कम पूँजी वाले शेयर में पंप-एंड-डंप धोखाधड़ी", "सामान्य दीर्घकालिक निवेश सलाह"],
                "kn": ["ಸಣ್ಣ ಕಂಪನಿಯ ಷೇರಿನಲ್ಲಿ ಪಂಪ್-ಆ್ಯಂಡ್-ಡಂಪ್ ವಂಚನೆ", "ಸಾಮಾನ್ಯ ದೀರ್ಘಕಾಲೀನ SIP ಸಲಹೆ"],
            }[lang],
            "correct_index": 0,
            "explanation": {
                "en": "Fixed entry windows + upper-circuit urgency on a surveilled small-cap stock is a classic pump-and-dump trap.",
                "hi": "निगरानी वाले छोटे शेयर को तय समय पर खरीदने का दबाव पंप-एंड-डंप जाल की पहचान है।",
                "kn": "ನಿಗಾ ಪಟ್ಟಿಯಲ್ಲಿರುವ ಸಣ್ಣ ಷೇರನ್ನು ನಿಗದಿತ ಸಮಯದಲ್ಲಿ ಖರೀದಿಸಲು ಒತ್ತಡ ಹಾಕುವುದು ಪಂಪ್-ಆ್ಯಂಡ್-ಡಂಪ್ ಬಲೆ.",
            }[lang],
            "source_url": "https://www.nseindia.com/reports/asm",
        },
        {
            "id": "q3_apk",
            "scenario": {
                "en": "A group claiming to be 'Motilal Oswal FII Desk' sends a link to download `fii-vip.apk` and enable 'Allow Unknown Sources'.",
                "hi": "'मोतीलाल ओसवाल FII डेस्क' नाम का ग्रुप `fii-vip.apk` डाउनलोड करने और 'Unknown Sources' चालू करने को कहता है।",
                "kn": "'ಮೋತಿಲಾಲ್ ಓಸ್ವಾಲ್ FII ಡೆಸ್ಕ್' ಹೆಸರಿನ ಗುಂಪು `fii-vip.apk` ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ 'Unknown Sources' ಆನ್ ಮಾಡಲು ಹೇಳುತ್ತದೆ.",
            }[lang],
            "options": {
                "en": ["Official institutional account", "HIGH RISK fake APK impersonation scam"],
                "hi": ["असली संस्थागत खाता", "उच्च जोखिम नकली APK और नाम का दुरुपयोग"],
                "kn": ["ಅಧಿಕೃತ ಸಂಸ್ಥೆಯ ಖಾತೆ", "ಹೆಚ್ಚಿನ ಅಪಾಯ ನಕಲಿ APK ವಂಚನೆ"],
            }[lang],
            "correct_index": 1,
            "explanation": {
                "en": "SEBI-registered brokers never distribute APKs on WhatsApp or offer FII/QIB accounts to retail investors.",
                "hi": "SEBI पंजीकृत ब्रोकर कभी व्हाट्सऐप पर APK नहीं भेजते और न ही खुदरा निवेशकों को FII खाते देते हैं।",
                "kn": "SEBI ನೋಂದಾಯಿತ ಬ್ರೋಕರ್‌ಗಳು ವಾಟ್ಸಾಪ್‌ನಲ್ಲಿ APK ಕಳುಹಿಸುವುದಿಲ್ಲ.",
            }[lang],
            "source_url": "https://www.sebi.gov.in/media/press-releases.html",
        },
    ]
    return {"language": lang, "questions": questions}


# ---------------------------------------------------------------------------
# (g) Family Guardian Mode (Consent-Based Alert)
# ---------------------------------------------------------------------------
def build_family_guardian_alert(
    verdict_result: VerdictResult,
    explanation: dict[str, Any],
    guardian_name: str,
    consent_given: bool,
) -> dict[str, Any]:
    """Generate a consent-based, privacy-masked alert message for a linked family guardian."""
    if not consent_given:
        return {
            "sent": False,
            "consent_required": True,
            "message": "Explicit user consent is required before notifying a family guardian.",
        }

    safe_name = guardian_name.strip() or "Family Guardian"
    top_flags = "; ".join(f.title for f in verdict_result.flags[:3]) or "No specific flags"
    alert_text = (
        f"Hi {safe_name}, your family member checked an investment message on Nivesh Rakshak.\n"
        f"Verdict: {verdict_result.verdict} (Risk Score: {verdict_result.risk_score}/100)\n"
        f"Summary: {explanation.get('badge', '')}\n"
        f"Key Red Flags: {top_flags}\n"
        f"Privacy: No raw chat text or phone numbers were shared. Helpline: 1930."
    )
    return {
        "sent": True,
        "consent_required": False,
        "guardian_name": safe_name,
        "verdict": verdict_result.verdict,
        "alert_text": alert_text,
    }


# ---------------------------------------------------------------------------
# (h) Telegram Bot & WhatsApp Cloud API Webhook Handlers
# ---------------------------------------------------------------------------
def _format_bot_reply(text: str, language: str = "en") -> dict[str, Any]:
    """Run the full Phase 1-4 pipeline for a forwarded bot message and return a concise cited reply."""
    ext = extract_findings(raw_input=text, input_type="text", use_offline_fallback=True)
    bundle = verify_extraction(ext, use_offline_fallback=True)
    assert bundle.verdict_result is not None
    exp = explain_verdict(bundle.verdict_result, ext, language=language, use_offline_fallback=True)

    flag_lines = [
        f"• {f['title']} ({f['source_url']})" for f in exp["flag_explanations"][:3]
    ]
    reply_text = (
        f"🛡️ Nivesh Rakshak Verdict: {bundle.verdict_result.verdict} "
        f"({bundle.verdict_result.risk_score}/100)\n"
        f"{exp['badge']}\n"
        f"{exp['summary']}\n"
        + ("\n".join(flag_lines) + "\n" if flag_lines else "")
        + "Helpline: 1930 | https://cybercrime.gov.in/"
    )
    return {
        "verdict": bundle.verdict_result.verdict,
        "risk_score": bundle.verdict_result.risk_score,
        "reply_text": reply_text,
    }


def handle_telegram_webhook(update: dict[str, Any], enabled: bool = False) -> dict[str, Any]:
    """Process a Telegram Bot API webhook update and return a sendMessage-ready reply."""
    if not enabled:
        return {"ok": False, "error": "Telegram bot webhook is disabled (ENABLE_BOT_WEBHOOKS=false)."}
    message = update.get("message") or {}
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    text = str(message.get("text") or message.get("caption") or "").strip()
    if not chat_id or not text:
        return {"ok": False, "error": "Missing chat.id or message text in Telegram update."}
    result = _format_bot_reply(text)
    return {
        "ok": True,
        "channel": "telegram",
        "method": "sendMessage",
        "chat_id": chat_id,
        "text": result["reply_text"],
        "verdict": result["verdict"],
    }


def handle_whatsapp_webhook(payload: dict[str, Any], enabled: bool = False) -> dict[str, Any]:
    """Process a WhatsApp Cloud API webhook payload and return a reply-ready structure."""
    if not enabled:
        return {"ok": False, "error": "WhatsApp webhook is disabled (ENABLE_BOT_WEBHOOKS=false)."}
    try:
        entry = (payload.get("entry") or [{}])[0]
        change = (entry.get("changes") or [{}])[0]
        value = change.get("value") or {}
        msg = (value.get("messages") or [{}])[0]
        sender = str(msg.get("from") or "")
        text = str((msg.get("text") or {}).get("body") or "").strip()
    except (IndexError, AttributeError):
        sender, text = "", ""
    if not sender or not text:
        return {"ok": False, "error": "Missing WhatsApp sender or message body."}
    result = _format_bot_reply(text)
    return {
        "ok": True,
        "channel": "whatsapp",
        "to_masked": f"[PHONE:+{sender[:2]}-XXXX]" if len(sender) >= 2 else "[PHONE:MASKED]",
        "text": result["reply_text"],
        "verdict": result["verdict"],
    }
