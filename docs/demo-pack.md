# Nivesh Rakshak — Hackathon Demo & Pitch Pack

## 1. Three Ready-to-Paste Demo Sample Inputs

### Sample A — Classic Foreign-Admin VIP & Fake APK Scam (`HIGH_RISK`)
```text
Group: Motilal Oswal Institutional QIB Desk
[24/11/26, 14:10] +65 8123 4567: Welcome from Motilal Oswal Institutional QIB Desk! I am SEBI registered adviser INH000099999.
[24/11/26, 14:11] +65 8123 4567: Download our official institutional trading app APK from https://fii-block-desk.in/fii-vip.apk and allow unknown sources.
[24/11/26, 14:12] +65 8123 4567: Guaranteed 300% assured returns today only! Deposit Rs 25,000 margin to 9876543210@ybl immediately.
```

### Sample B — Polite Pump-and-Dump on a Real Stock (`HIGH_RISK`)
```text
[26/11/26, 10:02] +91 98201 11223: Good morning friends! Members booked +42% profit yesterday on our morning call.
[26/11/26, 10:04] +91 98201 11223: Today's sure shot upper circuit pick: Buy GTLINFRA between 10:15 AM and 10:30 AM sharp at market price.
[26/11/26, 10:05] +91 98112 33445: Already booked +48% profit in RPOWER last week, buying GTLINFRA now before it locks!
```

### Sample C — Benign Retail Investor Chat (`NO_RED_FLAGS_FOUND`, Never `"safe"`)
```text
[26/11/26, 20:05] +91 98450 12345: Hey, I continued my monthly SIP in NIFTYBEES on Zerodha today.
[26/11/26, 20:06] +91 98451 67890: Nice, equity index funds take 5 to 7 years to compound and returns are market-linked with no guarantees.
```

---

## 2. 3-Minute Live Demo Script

- **0:00 – 0:30 | The Hook**: "Every week, retired parents and young earners in India are added to WhatsApp groups promising 300% returns or 'Motilal Oswal FII Block Deals'. They don't know how to cross-check SEBI registries, NSE ASM surveillance lists, or UPI handles. That's why we built **Nivesh Rakshak**."
- **0:30 – 1:15 | Live Demo #1 — Privacy-First Masking + Scam Verdict**:
  - Paste **Sample A**. Point immediately to the green banner: *"1 phone number hidden locally before upload — `+65` kept, digits never leave the browser."*
  - Click **Check for Scam Red Flags**. Show the 5-step pipeline progress and the crimson **`HIGH_RISK`** card.
  - Highlight: (1) Every single red flag has a clickable SEBI/Cybercrime citation + snapshot date, (2) the 5-stage Scam Playbook indicator lights up **Stage 4 (Fake App / APK)**, and (3) switch to **ಕನ್ನಡ (Kannada)** or **हिन्दी (Hindi)** + toggle **Elder Mode** and click **Listen (Voice Readout)**.
  - Open **Complaint Drafts**: show Cybercrime 1930, SEBI SCORES, and Bank Dispute drafts—pointing out `98******10@ybl` and `[PHONE:+65-XXXX]` (zero PII leaked).
- **1:15 – 2:00 | Live Demo #2 — Catching a Polite Pump-and-Dump**:
  - Paste **Sample B** (`GTLINFRA` + `RPOWER`, Indian `+91` numbers, polite tone).
  - Show how Nivesh Rakshak STILL catches it as **`HIGH_RISK`** because deterministic lookups combine NSE ASM surveillance + low market cap + 30d volume spike + fixed buy window (`10:15–10:30 AM`).
- **2:00 – 2:30 | Live Demo #3 — Honest Benign Handling & Differentiators**:
  - Paste **Sample C** (`NIFTYBEES` SIP on Zerodha). Point out the emerald badge says **`NO_RED_FLAGS_FOUND`**—NEVER `"safe"`—and still reminds the user to verify on SEBI's portal.
  - Briefly show the **Spot the Red Flag Quiz**, **Family Guardian consent alert**, and the **Data Sources & Snapshot Dates** honesty footer.
- **2:30 – 3:00 | Engineering & Safety Close**:
  - Highlight deterministic Python rules (LLM extracts & explains, never decides), prompt-injection resistance, 60-chat benchmark (`100%` precision/recall), and Cloud Run + Firestore + Cloud Scheduler architecture.

---

## 3. Pitch Slides Outline (10 Slides)

1. **Title**: Nivesh Rakshak — Privacy-First WhatsApp Investment-Scam Shield for India.
2. **The Problem**: Rising WhatsApp "VIP stock clubs", fake FII APKs, and low-cap pump-and-dumps targeting retail & elderly investors.
3. **Why Existing Tools Fail**: Fragmented registries (SEBI, NSE/BSE ASM, NPCI, WHOIS), English-only jargon, and privacy fears around uploading personal chats.
4. **Product Walkthrough**: Paste chat / `.zip` / screenshot / QR / UPI / URL → In-browser phone masking → Cited Verdict in English, Hindi, or Kannada → Ready-to-file 1930 & SEBI SCORES drafts.
5. **Architecture & Gemini 4 Stack**: `gemini-4-hydrogen` (structured schema + Vision OCR), `gemini-4-argon` (Google Search grounding + elder-friendly narrative), deterministic Python rules engine, Cloud Run + Firestore.
6. **Catching Invisible Scams (Pump-and-Dump)**: Real stock + polite tone caught via NSE/BSE ASM surveillance + market-cap + volume-spike + urgency window fusion.
7. **Trust, Safety & Honesty**: Never says `"safe"`, drops uncited claims, prompt-injection proof (`<<<UNTRUSTED_CONTENT>>>`), dated snapshot honesty table, zero chat logging.
8. **Evaluation Results**: 60-chat benchmark across scams, benign chats, pump-and-dumps, Hindi/Kannada, and screenshots/QRs/APKs (`100%` precision & recall, `p95 < 15s`, 52 automated tests).
9. **Differentiators & Reach**: Elder Mode + Voice Readout, Offline PWA Scam-Stage Cache, Family Guardian Mode, Learn Quiz, Telegram/WhatsApp Bot Webhooks.
10. **Roadmap & Impact**: Live SEBI/NSE/BSE daily Cloud Scheduler sync, broker & bank partnerships, and scaling to 10+ Indian languages.

---

## 4. Judge Q&A Prep

- **Privacy**: *"How do you protect sensitive WhatsApp chats?"*
  - Phone numbers are masked in-browser before upload (keeping only country codes). Zero chat text is stored or logged (verified by an automated log-capture PII-leak test). Complaint drafts mask both phone numbers and UPI local parts. The scam-pattern graph is strictly opt-in and stores only HMAC-SHA256 salted hashes.
- **Accuracy**: *"What if the LLM hallucinates a SEBI registration or misses a red flag?"*
  - The LLM never decides the verdict and never invents registry facts. All 12 rules run in deterministic Python against dated SEBI/NSE/BSE/NPCI snapshots plus URL-backed Google Search grounding. Any claim without a source URL is automatically dropped (`enforce_source_citations()`).
- **False Positives**: *"Won't you flag normal family finance chats discussing Zerodha or stocks?"*
  - Tested against 18 benign chats (including English, Hindi, and Kannada chats mentioning Zerodha, NIFTYBEES, RELIANCE, and "no guarantees"). Official broker domains (`zerodha.com`, `kite.zerodha.com`) are allow-listed, negated guarantees ("no guarantees") are excluded, and benign chats score `0` false positives (`NO_RED_FLAGS_FOUND`).
- **Legality / Liability**: *"Could a user sue if you say a chat is safe and they still lose money?"*
  - By design, Nivesh Rakshak **never** outputs `"safe"`. Even zero-flag chats return `NO_RED_FLAGS_FOUND` with explicit guidance to verify independently on `sebi.gov.in`. We provide educational risk signals and complaint drafts—never investment advice.
- **Scalability**: *"How does this scale during a viral scam wave?"*
  - Stateless FastAPI + Node/Vite containers on Cloud Run with autoscaling (`--max-instances 10`, `--concurrency 40`), in-memory/Firestore reference caches (sub-second deterministic path), per-IP sliding-window rate limiting, and an offline-cached PWA shell (`88 kB` gzipped) that works on 3G.
- **Business Model**: *"How does Nivesh Rakshak sustain itself?"*
  - Free for retail investors & families (public-good PWA + Telegram/WhatsApp bot). B2B2C licensing / API sponsorships with SEBI-registered brokers (protecting their brand from impersonation), banks/UPI apps (reducing 1930 fraud disputes), and investor-education grants (SEBI IPEF / CSR).

---

## 5. 90-Second Demo Video Script

- **0:00–0:15 (Visual: Mobile screen showing a WhatsApp "Motilal Oswal VIP" group)**
  - *VO*: "Every day, millions of Indians receive WhatsApp messages promising 300% guaranteed stock returns or fake institutional APKs. One tap can wipe out a family's savings."
- **0:15–0:35 (Visual: User pastes chat into Nivesh Rakshak PWA; green "Numbers Hidden Locally" badge flashes)**
  - *VO*: "Meet Nivesh Rakshak. Before anything leaves your phone, phone numbers are masked right inside your browser—keeping only the country code."
- **0:35–0:55 (Visual: 5-step pipeline completes → Crimson `HIGH_RISK` card → Tap Kannada + Elder Mode + Voice Readout)**
  - *VO*: "Gemini 4 extracts entities and OCRs screenshots, while deterministic Python rules verify SEBI registries, NSE surveillance lists, UPI handles, and typosquat domains—returning a cited verdict in Kannada, Hindi, or English with Elder Mode voice readout."
- **0:55–1:15 (Visual: Pump-and-dump GTLINFRA check → Masked 1930 & SEBI SCORES complaint drafts → Evidence Card PNG download)**
  - *VO*: "It even catches polite pump-and-dumps on real stocks, generates masked 1930 and SEBI SCORES complaint drafts, and lets you alert a family guardian with one tap."
- **1:15–1:30 (Visual: Architecture & 60-chat 100% precision/recall benchmark overlay)**
  - *VO*: "Nivesh Rakshak: Privacy-first, SEBI-cited protection before you invest."
