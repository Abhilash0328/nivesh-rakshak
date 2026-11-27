"""Elder-friendly multilingual verdict explanations in English, Hindi, and Kannada (Phase 4).

Design rules:
1. Plain, respectful, elder-friendly tone (uses polite 'आप' in Hindi and 'ನೀವು' in Kannada).
2. Every red-flag explanation carries its mandatory citation (source_name, source_url, snapshot_date).
3. Never claims an input is 'safe'—even NO_RED_FLAGS_FOUND advises verifying with SEBI before paying.
"""

from __future__ import annotations

import os
from typing import Any, Literal

from backend.app.extractor import ExtractionResult
from backend.app.rules import VerdictResult

SupportedLanguage = Literal["en", "hi", "kn"]

_VERDICT_COPY: dict[str, dict[str, dict[str, str]]] = {
    "HIGH_RISK": {
        "en": {
            "badge": "HIGH RISK — Do Not Send Money",
            "summary": (
                "Strong warning signs of an investment scam were found. Please do not transfer "
                "money, do not install any app from links, and check with a trusted family member first."
            ),
        },
        "hi": {
            "badge": "उच्च जोखिम — कृपया पैसे न भेजें",
            "summary": (
                "इन संदेशों में निवेश धोखाधड़ी के गंभीर संकेत मिले हैं। कृपया अभी कोई पैसा न भेजें, "
                "किसी लिंक से कोई ऐप डाउनलोड न करें और पहले परिवार के किसी विश्वसनीय सदस्य से बात करें।"
            ),
        },
        "kn": {
            "badge": "ಹೆಚ್ಚಿನ ಅಪಾಯ — ದಯವಿಟ್ಟು ಹಣ ಕಳುಹಿಸಬೇಡಿ",
            "summary": (
                "ಈ ಸಂದೇಶಗಳಲ್ಲಿ ಹೂಡಿಕೆ ವಂಚನೆಯ ಗಂಭೀರ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿವೆ. ದಯವಿಟ್ಟು ಈಗಲೇ ಯಾವುದೇ ಹಣ "
                "ವರ್ಗಾಯಿಸಬೇಡಿ, ಲಿಂಕ್‌ನಿಂದ ಯಾವುದೇ ಆ್ಯಪ್ ಡೌನ್‌ಲೋಡ್ ಮಾಡಬೇಡಿ ಮತ್ತು ಮೊದಲು ಕುಟುಂಬದವರೊಂದಿಗೆ ಮಾತನಾಡಿ."
            ),
        },
    },
    "CAUTION": {
        "en": {
            "badge": "CAUTION — Verify Before Acting",
            "summary": (
                "Some warning signs were found. Please pause and verify the adviser, stock, or "
                "payment details on official SEBI and NSE/BSE websites before taking any step."
            ),
        },
        "hi": {
            "badge": "सावधान — आगे बढ़ने से पहले जाँच करें",
            "summary": (
                "यहाँ कुछ संदिग्ध संकेत मिले हैं। कृपया जल्दबाज़ी न करें और कोई भी पैसा लगाने से पहले "
                "SEBI या NSE/BSE की आधिकारिक वेबसाइट पर पूरी जानकारी जाँच लें।"
            ),
        },
        "kn": {
            "badge": "ಎಚ್ಚರಿಕೆ — ಮುಂದುವರಿಯುವ ಮೊದಲು ಪರಿಶೀಲಿಸಿ",
            "summary": (
                "ಇಲ್ಲಿ ಕೆಲವು ಅನುಮಾನಾಸ್ಪದ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿವೆ. ದಯವಿಟ್ಟು ಆತುರಪಡಬೇಡಿ; ಹಣ ಹೂಡುವ ಮೊದಲು "
                "ಅಧಿಕೃತ SEBI ಅಥವಾ NSE/BSE ವೆಬ್‌ಸೈಟ್‌ನಲ್ಲಿ ವಿವರಗಳನ್ನು ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ."
            ),
        },
    },
    "NO_RED_FLAGS_FOUND": {
        "en": {
            "badge": "No Known Red Flags Found",
            "summary": (
                "We did not find known scam signals in the text you shared. However, this does not "
                "guarantee an offer is genuine—always verify any adviser or payment handle on SEBI's portal."
            ),
        },
        "hi": {
            "badge": "कोई ज्ञात खतरे का संकेत नहीं मिला",
            "summary": (
                "आपके द्वारा भेजे गए संदेश में अभी कोई ज्ञात धोखाधड़ी का संकेत नहीं मिला। फिर भी, "
                "यह किसी योजना के असली होने की गारंटी नहीं है—पैसे देने से पहले SEBI पोर्टल पर जाँच ज़रूर करें।"
            ),
        },
        "kn": {
            "badge": "ಯಾವುದೇ ತಿಳಿದ ಅಪಾಯದ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿಲ್ಲ",
            "summary": (
                "ನೀವು ಹಂಚಿಕೊಂಡ ಸಂದೇಶದಲ್ಲಿ ಸದ್ಯಕ್ಕೆ ತಿಳಿದ ವಂಚನೆಯ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿಲ್ಲ. ಆದರೂ ಇದು "
                "ಸಂಪೂರ್ಣ ಖಚಿತತೆ ಅಲ್ಲ—ಹಣ ಪಾವತಿಸುವ ಮೊದಲು ಅಧಿಕೃತ SEBI ಜಾಲತಾಣದಲ್ಲಿ ಪರಿಶೀಲಿಸಿ."
            ),
        },
    },
}

_STAGE_COPY: dict[str, dict[str, str]] = {
    "none": {
        "en": "No active scam-script stage detected.",
        "hi": "किसी सक्रिय धोखाधड़ी चरण के संकेत नहीं मिले।",
        "kn": "ಯಾವುದೇ ಸಕ್ರಿಯ ವಂಚನೆ ಹಂತ ಕಂಡುಬಂದಿಲ್ಲ.",
    },
    "hook": {
        "en": "Stage 1 (Hook): Strangers invite you to a stock tips group with big claims.",
        "hi": "चरण 1 (ललचाना): अनजान लोग बड़े मुनाफे का वादा करके आपको शेयर टिप्स ग्रुप में जोड़ते हैं।",
        "kn": "ಹಂತ 1 (ಆಕರ್ಷಣೆ): ಅಪರಿಚಿತರು ದೊಡ್ಡ ಲಾಭದ ಭರವಸೆ ನೀಡಿ ನಿಮ್ಮನ್ನು ಷೇರು ಗುಂಪಿಗೆ ಸೇರಿಸುತ್ತಾರೆ.",
    },
    "fake_wins": {
        "en": "Stage 2 (Fake Wins): Group members post repeated profit screenshots to build false trust.",
        "hi": "चरण 2 (नकली मुनाफा): भरोसा जीतने के लिए ग्रुप में बार-बार एक जैसे मुनाफे के दावे और स्क्रीनशॉट डाले जाते हैं।",
        "kn": "ಹಂತ 2 (ನಕಲಿ ಲಾಭ): ನಂಬಿಕೆ ಹುಟ್ಟಿಸಲು ಗುಂಪಿನಲ್ಲಿ ಒಂದೇ ರೀತಿಯ ಲಾಭದ ಸಂದೇಶಗಳು ಮತ್ತು ಸ್ಕ್ರೀನ್‌ಶಾಟ್‌ಗಳನ್ನು ಹಂಚಿಕೊಳ್ಳುತ್ತಾರೆ.",
    },
    "vip_group": {
        "en": "Stage 3 (VIP Group & Margin Payment): You are moved to a VIP group and asked to pay via personal UPI.",
        "hi": "चरण 3 (VIP ग्रुप और भुगतान): आपको नए VIP ग्रुप में ले जाकर निजी UPI खाते में पैसे जमा करने को कहा जाता है।",
        "kn": "ಹಂತ 3 (VIP ಗುಂಪು ಮತ್ತು ಪಾವತಿ): ನಿಮ್ಮನ್ನು ಹೊಸ VIP ಗುಂಪಿಗೆ ಕರೆದೊಯ್ದು ವೈಯಕ್ತಿಕ UPI ಖಾತೆಗೆ ಹಣ ಕಳುಹಿಸಲು ಕೇಳುತ್ತಾರೆ.",
    },
    "app_download": {
        "en": "Stage 4 (Fake App / APK): Scammers push an unofficial APK or look-alike website showing fake profits.",
        "hi": "चरण 4 (नकली ऐप / APK): ठग Play Store के बाहर से नकली APK ऐप या मिलती-जुलती वेबसाइट खुलवाते हैं।",
        "kn": "ಹಂತ 4 (ನಕಲಿ ಆ್ಯಪ್ / APK): ವಂಚಕರು Play Store ಹೊರಗಿನ ನಕಲಿ APK ಆ್ಯಪ್ ಅಥವಾ ನಕಲಿ ವೆಬ್‌ಸೈಟ್ ಬಳಸಲು ಹೇಳುತ್ತಾರೆ.",
    },
    "withdrawal_block": {
        "en": "Stage 5 (Withdrawal Block): When you try to withdraw money, they demand extra 'tax' or 'unlock' fees.",
        "hi": "चरण 5 (निकासी रोकना): पैसे निकालने पर वे 'टैक्स' या 'अनलॉक फीस' के नाम पर और पैसे माँगते हैं।",
        "kn": "ಹಂತ 5 (ಹಣ ಹಿಂಪಡೆಯುವಿಕೆ ತಡೆ): ನೀವು ಹಣ ಹಿಂಪಡೆಯಲು ಹೋದಾಗ 'ತೆರಿಗೆ' ಅಥವಾ 'ಶುಲ್ಕ' ಎಂದು ಇನ್ನಷ್ಟು ಹಣ ಕೇಳುತ್ತಾರೆ.",
    },
}

_RULE_LOCALIZED: dict[str, dict[str, dict[str, str]]] = {
    "foreign_admin_number": {
        "en": {
            "title": "Foreign phone number running an Indian stock group",
            "plain": "A phone number from outside India is promoting Indian stock tips. Genuine SEBI-registered advisers in India operate through official Indian channels.",
        },
        "hi": {
            "title": "विदेशी नंबर से भारतीय शेयर टिप्स ग्रुप चलाया जा रहा है",
            "plain": "भारत के बाहर के फोन नंबर से भारतीय शेयर बाजार के टिप्स दिए जा रहे हैं। असली SEBI पंजीकृत सलाहकार विदेशी व्हाट्सऐप नंबरों से टिप्स नहीं देते।",
        },
        "kn": {
            "title": "ವಿದೇಶಿ ಫೋನ್ ಸಂಖ್ಯೆಯಿಂದ ಭಾರತೀಯ ಷೇರು ಸಲಹೆ ಗುಂಪು",
            "plain": "ಭಾರತದ ಹೊರಗಿನ ಫೋನ್ ಸಂಖ್ಯೆಯಿಂದ ಭಾರತೀಯ ಷೇರು ಮಾರುಕಟ್ಟೆ ಸಲಹೆಗಳನ್ನು ನೀಡಲಾಗುತ್ತಿದೆ. ನಿಜವಾದ SEBI ನೋಂದಾಯಿತ ಸಲಹೆಗಾರರು ವಿದೇಶಿ ಸಂಖ್ಯೆಗಳಿಂದ ಹೀಗೆ ಮಾಡುವುದಿಲ್ಲ.",
        },
    },
    "unregistered_adviser": {
        "en": {
            "title": "Adviser or SEBI registration number could not be verified",
            "plain": "The adviser name or SEBI number mentioned here was not found in the SEBI registered intermediaries reference list.",
        },
        "hi": {
            "title": "सलाहकार या SEBI पंजीकरण संख्या की पुष्टि नहीं हुई",
            "plain": "यहाँ बताया गया सलाहकार का नाम या SEBI नंबर हमारी SEBI पंजीकृत सूची में नहीं मिला। बिना जाँच किसी को फीस न दें।",
        },
        "kn": {
            "title": "ಸಲಹೆಗಾರರು ಅಥವಾ SEBI ನೋಂದಣಿ ಸಂಖ್ಯೆ ದೃಢಪಟ್ಟಿಲ್ಲ",
            "plain": "ಇಲ್ಲಿ ಉಲ್ಲೇಖಿಸಿದ ಸಲಹೆಗಾರರ ಹೆಸರು ಅಥವಾ SEBI ಸಂಖ್ಯೆ ನಮ್ಮ SEBI ನೋಂದಾಯಿತ ಪಟ್ಟಿಯಲ್ಲಿ ಕಂಡುಬಂದಿಲ್ಲ.",
        },
    },
    "registered_adviser_impersonation": {
        "en": {
            "title": "Fake use of a well-known broker or celebrity name",
            "plain": "This message uses a trusted broker or public figure's name to pitch special VIP/FII deals or discounts. Real brokers do not offer FII block deals on WhatsApp.",
        },
        "hi": {
            "title": "जाने-माने ब्रोकर या प्रसिद्ध व्यक्ति के नाम का दुरुपयोग",
            "plain": "यह संदेश किसी बड़े ब्रोकर या प्रसिद्ध व्यक्ति के नाम पर VIP या FII ब्लॉक डील का लालच दे रहा है। असली ब्रोकर व्हाट्सऐप पर ऐसे ऑफर नहीं देते।",
        },
        "kn": {
            "title": "ಪ್ರಸಿದ್ಧ ಬ್ರೋಕರ್ ಅಥವಾ ಗಣ್ಯರ ಹೆಸರಿನ ದುರುಪಯೋಗ",
            "plain": "ಈ ಸಂದೇಶವು ಪ್ರಸಿದ್ಧ ಬ್ರೋಕರ್ ಅಥವಾ ವ್ಯಕ್ತಿಯ ಹೆಸರನ್ನು ಬಳಸಿ VIP ಅಥವಾ FII ಡೀಲ್ ಆಮಿಷ ಒಡ್ಡುತ್ತಿದೆ. ನಿಜವಾದ ಬ್ರೋಕರ್‌ಗಳು ವಾಟ್ಸಾಪ್‌ನಲ್ಲಿ ಇಂತಹ ಆಫರ್ ನೀಡುವುದಿಲ್ಲ.",
        },
    },
    "guaranteed_returns": {
        "en": {
            "title": "Promise of guaranteed or risk-free stock profits",
            "plain": "No one can legally promise guaranteed or risk-free returns in the stock market. SEBI strictly forbids registered advisers from making such promises.",
        },
        "hi": {
            "title": "शेयर बाजार में पक्के या बिना जोखिम मुनाफे का वादा",
            "plain": "शेयर बाजार में कोई भी पक्के या बिना जोखिम मुनाफे की गारंटी नहीं दे सकता। SEBI के नियमों के अनुसार ऐसा वादा करना गैर-कानूनी है।",
        },
        "kn": {
            "title": "ಷೇರು ಮಾರುಕಟ್ಟೆಯಲ್ಲಿ ಖಚಿತ ಅಥವಾ ಅಪಾಯರಹಿತ ಲಾಭದ ಭರವಸೆ",
            "plain": "ಷೇರು ಮಾರುಕಟ್ಟೆಯಲ್ಲಿ ಯಾರೂ ಖಚಿತ ಅಥವಾ ಅಪಾಯರಹಿತ ಲಾಭದ ಭರವಸೆ ನೀಡಲು ಸಾಧ್ಯವಿಲ್ಲ. SEBI ನಿಯಮಗಳ ಪ್ರಕಾರ ಇಂತಹ ಭರವಸೆ ನೀಡುವುದು ನಿಷಿದ್ಧವಾಗಿದೆ.",
        },
    },
    "repeated_identical_profit_claims": {
        "en": {
            "title": "Same profit message repeated by multiple accounts",
            "plain": "Different accounts are posting the exact same profit message. Scam groups use fake member accounts to create false confidence.",
        },
        "hi": {
            "title": "कई खातों से एक जैसा मुनाफे का संदेश",
            "plain": "अलग-अलग नंबरों से बिल्कुल एक जैसे मुनाफे के संदेश भेजे जा रहे हैं। ठग अक्सर नकली सदस्यों से झूठा भरोसा बनाते हैं।",
        },
        "kn": {
            "title": "ಹಲವು ಖಾತೆಗಳಿಂದ ಒಂದೇ ರೀತಿಯ ಲಾಭದ ಸಂದೇಶಗಳು",
            "plain": "ಬೇರೆ ಬೇರೆ ಸಂಖ್ಯೆಗಳಿಂದ ಒಂದೇ ರೀತಿಯ ಲಾಭದ ಸಂದೇಶಗಳು ಬರುತ್ತಿವೆ. ವಂಚಕ ಗುಂಪುಗಳು ನಕಲಿ ಸದಸ್ಯರ ಮೂಲಕ ಸುಳ್ಳು ನಂಬಿಕೆ ಹುಟ್ಟಿಸುತ್ತವೆ.",
        },
    },
    "group_migration_evasion": {
        "en": {
            "title": "Urgent move to a 'new backup group' after a ban",
            "plain": "Admins are asking everyone to shift to a new backup group because the old one was banned—a strong sign the group was reported for fraud.",
        },
        "hi": {
            "title": "पुराना ग्रुप बंद होने के बाद नए बैकअप ग्रुप में बुलाना",
            "plain": "पुराना ग्रुप बंद या बैन होने का बहाना बनाकर तुरंत नए VIP ग्रुप में जुड़ने को कहा जा रहा है। यह धोखाधड़ी छिपाने का पुराना तरीका है।",
        },
        "kn": {
            "title": "ಹಳೆಯ ಗುಂಪು ನಿಷೇಧವಾದ ನಂತರ ಹೊಸ ಗುಂಪಿಗೆ ಕರೆಯುವುದು",
            "plain": "ಹಳೆಯ ಗುಂಪು ಬ್ಯಾನ್ ಆಗಿದೆ ಎಂದು ಹೇಳಿ ತಕ್ಷಣ ಹೊಸ VIP ಗುಂಪಿಗೆ ಸೇರಲು ಕೇಳುತ್ತಿದ್ದಾರೆ. ಇದು ವಂಚನೆ ಮರೆಮಾಚುವ ಸಾಮಾನ್ಯ ತಂತ್ರವಾಗಿದೆ.",
        },
    },
    "apk_sideload_request": {
        "en": {
            "title": "Request to install an unofficial APK file",
            "plain": "You are being asked to download an APK app directly from a link instead of Google Play Store or Apple App Store. These fake apps can steal your money and OTPs.",
        },
        "hi": {
            "title": "अनधिकृत APK ऐप डाउनलोड करने के लिए कहना",
            "plain": "आपको Play Store के बाहर से सीधे लिंक द्वारा APK ऐप इंस्टॉल करने को कहा जा रहा है। ऐसे नकली ऐप आपके पैसे और OTP चुरा सकते हैं।",
        },
        "kn": {
            "title": "ಅನಧಿಕೃತ APK ಆ್ಯಪ್ ಡೌನ್‌ಲೋಡ್ ಮಾಡಲು ಕೇಳುವುದು",
            "plain": "Google Play Store ಹೊರಗಿನ ಲಿಂಕ್‌ನಿಂದ APK ಆ್ಯಪ್ ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡಲು ಕೇಳಲಾಗುತ್ತಿದೆ. ಇಂತಹ ನಕಲಿ ಆ್ಯಪ್‌ಗಳು ನಿಮ್ಮ ಹಣ ಮತ್ತು OTP ಕದಿಯಬಹುದು.",
        },
    },
    "lookalike_or_new_domain": {
        "en": {
            "title": "Fake look-alike or very newly created website",
            "plain": "This website link imitates a real broker or was created very recently. Always type your broker's official website address yourself.",
        },
        "hi": {
            "title": "असली ब्रोकर जैसी दिखने वाली नकली या नई वेबसाइट",
            "plain": "यह वेबसाइट किसी असली ब्रोकर की नकल कर रही है या हाल ही में बनाई गई है। हमेशा अपने ब्रोकर का आधिकारिक ऐप या वेबसाइट ही खोलें।",
        },
        "kn": {
            "title": "ನಿಜವಾದ ಬ್ರೋಕರ್ ತರಹ ಕಾಣುವ ನಕಲಿ ಅಥವಾ ಹೊಸ ವೆಬ್‌ಸೈಟ್",
            "plain": "ಈ ವೆಬ್‌ಸೈಟ್ ಲಿಂಕ್ ಪ್ರಸಿದ್ಧ ಬ್ರೋಕರ್‌ನ ನಕಲು ಆಗಿದೆ ಅಥವಾ ಇತ್ತೀಚೆಗೆ ರಚಿಸಲಾಗಿದೆ. ಯಾವಾಗಲೂ ಅಧಿಕೃತ ವೆಬ್‌ಸೈಟ್ ಮಾತ್ರ ಬಳಸಿ.",
        },
    },
    "suspicious_investment_upi": {
        "en": {
            "title": "Personal UPI ID asking for investment money",
            "plain": "You are asked to pay investment money to a personal UPI ID instead of a SEBI-verified (@valid) broker handle. Legitimate brokers never collect trading funds into personal accounts.",
        },
        "hi": {
            "title": "निवेश के लिए निजी UPI आईडी पर पैसे मँगवाना",
            "plain": "आपसे SEBI प्रमाणित (@valid) खाते के बजाय किसी निजी UPI आईडी पर पैसे भेजने को कहा जा रहा है। असली ब्रोकर कभी निजी खाते में पैसे नहीं लेते।",
        },
        "kn": {
            "title": "ಹೂಡಿಕೆಗಾಗಿ ವೈಯಕ್ತಿಕ UPI ಐಡಿಗೆ ಹಣ ಕೇಳುವುದು",
            "plain": "SEBI ದೃಢೀಕೃತ (@valid) ಖಾತೆಯ ಬದಲು ವೈಯಕ್ತಿಕ UPI ಐಡಿಗೆ ಹಣ ಕಳುಹಿಸಲು ಕೇಳಲಾಗುತ್ತಿದೆ. ನಿಜವಾದ ಬ್ರೋಕರ್‌ಗಳು ವೈಯಕ್ತಿಕ ಖಾತೆಗೆ ಹಣ ಪಡೆಯುವುದಿಲ್ಲ.",
        },
    },
    "stock_under_surveillance": {
        "en": {
            "title": "Promoted stock is under NSE/BSE surveillance",
            "plain": "The stock being pushed here is currently on the exchange ASM/GSM watch list due to unusual price swings or high risk.",
        },
        "hi": {
            "title": "बताया गया शेयर NSE/BSE की निगरानी सूची में है",
            "plain": "जिस शेयर को खरीदने के लिए कहा जा रहा है, वह असामान्य उतार-चढ़ाव के कारण एक्सचेंज की ASM/GSM निगरानी सूची में है।",
        },
        "kn": {
            "title": "ಸೂಚಿಸಿದ ಷೇರು NSE/BSE ನಿಗಾ ಪಟ್ಟಿಯಲ್ಲಿದೆ",
            "plain": "ಇಲ್ಲಿ ಖರೀದಿಸಲು ಹೇಳುತ್ತಿರುವ ಷೇರು ಅಸಹಜ ಬೆಲೆ ಏರಿಳಿತದ ಕಾರಣದಿಂದ NSE/BSE ನ ASM/GSM ನಿಗಾ ಪಟ್ಟಿಯಲ್ಲಿದೆ.",
        },
    },
    "pump_and_dump_pattern": {
        "en": {
            "title": "Signs of a coordinated pump-and-dump scheme",
            "plain": "A small-cap stock with a sudden price/volume jump is being pushed with strict buy timings ('buy now before upper circuit'). Operators push retail buyers in and then sell at the top.",
        },
        "hi": {
            "title": "पंप-एंड-डंप (कृत्रिम तेजी) धोखाधड़ी के संकेत",
            "plain": "कम पूँजी वाले शेयर को तय समय पर तुरंत खरीदने का दबाव बनाया जा रहा है। इसमें ठग पहले खुद शेयर खरीदकर दाम बढ़ाते हैं और बाद में बेचकर निकल जाते हैं।",
        },
        "kn": {
            "title": "ಪಂಪ್-ಆ್ಯಂಡ್-ಡಂಪ್ (ಕೃತಕ ಏರಿಕೆ) ವಂಚನೆಯ ಲಕ್ಷಣ",
            "plain": "ಸಣ್ಣ ಕಂಪನಿಯ ಷೇರನ್ನು ನಿಗದಿತ ಸಮಯದಲ್ಲಿ ತಕ್ಷಣ ಖರೀದಿಸಲು ಒತ್ತಡ ಹಾಕಲಾಗುತ್ತಿದೆ. ವಂಚಕರು ಬೆಲೆ ಏರಿಸಿ ನಂತರ ಮಾರಾಟ ಮಾಡುವುದರಿಂದ ಸಾಮಾನ್ಯ ಹೂಡಿಕೆದಾರರಿಗೆ ನಷ್ಟವಾಗುತ್ತದೆ.",
        },
    },
    "fake_profit_screenshot_signals": {
        "en": {
            "title": "Profit screenshot shows signs of editing or tampering",
            "plain": "Visual checks spotted mismatched fonts, numbers, or layout cues commonly seen in doctored profit screenshots.",
        },
        "hi": {
            "title": "मुनाफे के स्क्रीनशॉट में छेड़छाड़ के संकेत",
            "plain": "स्क्रीनशॉट की जाँच में अक्षरों या समय में असमानता दिखी है, जो अक्सर नकली मुनाफे की तस्वीरों में होती है।",
        },
        "kn": {
            "title": "ಲಾಭದ ಸ್ಕ್ರೀನ್‌ಶಾಟ್‌ನಲ್ಲಿ ತಿದ್ದುಪಡಿಯ ಲಕ್ಷಣಗಳು",
            "plain": "ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ಪರಿಶೀಲನೆಯಲ್ಲಿ ಅಕ್ಷರಗಳ ಅಥವಾ ಸಮಯದ ವ್ಯತ್ಯಾಸ ಕಂಡುಬಂದಿದೆ; ಇದು ನಕಲಿ ಲಾಭದ ಚಿತ್ರಗಳಲ್ಲಿ ಸಾಮಾನ್ಯವಾಗಿ ಕಾಣಿಸುತ್ತದೆ.",
        },
    },
}


def normalize_language(language: str | None) -> SupportedLanguage:
    """Normalize user language code to 'en', 'hi', or 'kn' (default 'en')."""
    code = (language or "en").strip().lower()
    if code in ("hi", "hindi", "हिन्दी", "हिंदी"):
        return "hi"
    if code in ("kn", "kannada", "ಕನ್ನಡ"):
        return "kn"
    return "en"


def _optional_argon_polish(
    base_summary: str,
    verdict: str,
    flag_titles: list[str],
    language: SupportedLanguage,
    use_offline_fallback: bool,
) -> str:
    """Optionally polish the summary with gemini-4-argon while keeping verdict & facts intact."""
    api_key = os.getenv("GEMINI_API_KEY", "")
    if use_offline_fallback or not api_key or api_key == "MY_GEMINI_API_KEY":
        return base_summary

    lang_name = {"en": "English", "hi": "Hindi (natural polite Devanagari)", "kn": "Kannada (natural polite Kannada script)"}[language]
    try:
        from google import genai  # type: ignore[import-not-found]

        client = genai.Client(api_key=api_key)
        prompt = (
            f"Rewrite this short investment-scam alert in warm, clear, elder-friendly {lang_name} "
            "in 2-3 short sentences. NEVER use the word 'safe'. Keep the exact risk level "
            f"({verdict}). Red flags: {', '.join(flag_titles) or 'None'}.\n"
            f"Draft: {base_summary}"
        )
        resp = client.models.generate_content(model="gemini-4-argon", contents=prompt)
        polished = (resp.text or "").strip()
        if polished and "safe" not in polished.lower():
            return polished
    except Exception:  # noqa: BLE001
        pass
    return base_summary


def explain_verdict(
    verdict_result: VerdictResult,
    extraction: ExtractionResult,
    language: str = "en",
    use_offline_fallback: bool = True,
) -> dict[str, Any]:
    """Generate elder-friendly, cited explanations and a voice-readout script in en/hi/kn."""
    lang = normalize_language(language)
    v_copy = _VERDICT_COPY[verdict_result.verdict][lang]
    stage_text = _STAGE_COPY.get(verdict_result.scam_stage, _STAGE_COPY["none"])[lang]

    flag_explanations: list[dict[str, Any]] = []
    for flag in verdict_result.flags:
        loc = _RULE_LOCALIZED.get(flag.rule_id, {}).get(lang)
        title = loc["title"] if loc else flag.title
        plain = loc["plain"] if loc else flag.reason
        flag_explanations.append(
            {
                "rule_id": flag.rule_id,
                "severity": flag.severity,
                "title": title,
                "explanation": plain,
                "technical_reason": flag.reason,
                "source_name": flag.source_name,
                "source_url": flag.source_url,
                "snapshot_date": flag.snapshot_date,
                "message_indices": flag.message_indices,
            }
        )

    summary = _optional_argon_polish(
        base_summary=v_copy["summary"],
        verdict=verdict_result.verdict,
        flag_titles=[f["title"] for f in flag_explanations],
        language=lang,
        use_offline_fallback=use_offline_fallback,
    )

    top_points = " ".join(f["title"] + "." for f in flag_explanations[:3])
    voice_script = f"{v_copy['badge']}. {summary} {top_points}".strip()

    return {
        "language": lang,
        "verdict": verdict_result.verdict,
        "badge": v_copy["badge"],
        "summary": summary,
        "scam_stage": verdict_result.scam_stage,
        "scam_stage_explanation": stage_text,
        "masked_numbers_count": extraction.masked_count,
        "flag_explanations": flag_explanations,
        "voice_script": voice_script,
    }
